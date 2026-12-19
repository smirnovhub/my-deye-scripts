import argparse
import asyncio

from typing import Any, List, Optional, Type, cast

from datetime import datetime

from common.exceptions.deye_exceptions import DeyeKnownException
from common.exceptions.deye_exceptions import DeyeValueException
from deye.src.loggers.deye_logger import DeyeLogger
from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.enum.deye_base_enum import DeyeBaseEnum
from deye.src.registers.enum.deye_parallel_mode import DeyeParallelMode
from deye.src.registers.read_only.parallel.data.deye_parralel_mode_data import DeyeParallelModeData
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor
from deye.src.solarman.deye_modbus_interactor_async import DeyeModbusInteractorAsync
from deye.src.utils.deye_utils import DeyeUtils

class DeyeRegisterProcessor:
  def __init__(self):
    self.interactors: List[DeyeModbusInteractorAsync] = []
    self.master_interactor: Optional[DeyeModbusInteractorAsync] = None
    self.registers = DeyeRegisters()

  def get_arg_name(self, register: DeyeRegister, action: str) -> str:
    return f'--{action}-{register.name.replace("_", "-")}'

  def get_arg_desc(self, register: DeyeRegister, action: str) -> str:
    return f'{action} {register.name.replace("_", " ")}' if not register.suffix else f'{action} {register.name.replace("_", " ")}, {register.suffix.replace("%", "%%")}'

  def get_write_limit_desc(self, register: DeyeRegister) -> str:
    if isinstance(register.value, DeyeBaseEnum):
      return ', '.join(str(enum_item) for enum_item in type(register.value) if enum_item.value >= 0)
    else:
      return f'from {register.min_value} to {register.max_value}'

  def get_register_type(self, register: DeyeRegister) -> Type[Any]:
    if isinstance(register.value, DeyeBaseEnum):
      return str
    elif isinstance(register.value, datetime):
      return str
    else:
      return type(register.value)

  def add_command_line_parameters(self, parser: argparse.ArgumentParser):
    try:
      for register in self.registers.read_only_registers:
        parser.add_argument(
          self.get_arg_name(register, 'get'),
          action = 'store_true',
          help = self.get_arg_desc(register, 'get'),
        )

      for register in self.registers.read_write_registers:
        set_help = f'{self.get_arg_desc(register, "set")} ({self.get_write_limit_desc(register)})' if type(
          register.value) is not str else f'{self.get_arg_desc(register, "set")}'

        parser.add_argument(
          self.get_arg_name(register, 'get'),
          action = 'store_true',
          help = self.get_arg_desc(register, 'get'),
        )

        parser.add_argument(
          self.get_arg_name(register, 'set'),
          metavar = register.suffix,
          type = self.get_register_type(register),
          help = set_help,
        )

    except Exception as e:
      raise DeyeUtils.get_reraised_exception(e, 'Error while adding parameters') from e

  def check_parameters(self, parser: argparse.ArgumentParser, args: argparse.Namespace) -> bool:
    try:
      for register in self.registers.read_write_registers:
        arg_name = f'set_{register.name}'
        if hasattr(args, arg_name):
          value = getattr(args, arg_name)
          if value is not None and type(value) is not str and (value < register.min_value
                                                               or value > register.max_value):
            parser.error(f'argument --{arg_name.replace("_", "-")}: should be {self.get_write_limit_desc(register)}')
            return False

      return True
    except Exception as e:
      raise DeyeUtils.get_reraised_exception(e, 'Error while checking parameters') from e

  async def process_parameters(self, args: argparse.Namespace):
    if len(self.interactors) < 2 or not args.only_accumulated:
      for interactor in self.interactors:
        for register in self.get_registers_to_process(args):
          try:
            if register.can_read(interactor):
              register.read([interactor])
              addr_list = ' ' + str(register.addresses) if args.print_addresses else ''
              suffix = f' {register.suffix}'.rstrip()

              if isinstance(register.value, DeyeBaseEnum):
                value = str(register.value)
              else:
                value = register.pretty_value

              print(f'{interactor.name}_{register.name}{addr_list} = {value}{suffix}')
          except Exception as e:
            raise DeyeUtils.get_reraised_exception(
              e, f'Error while reading register {register.name} from {interactor.name}') from e

    if len(self.interactors) > 1:
      base_interactors = cast(List[DeyeModbusInteractor], self.interactors)
      for register in self.get_registers_to_process(args):
        try:
          if register.can_accumulate:
            register.read(base_interactors)
            addr_list = ' ' + str(register.addresses) if args.print_addresses else ''
            suffix = f' {register.suffix}'.rstrip()

            if isinstance(register.value, DeyeBaseEnum):
              value = str(register.value)
            else:
              value = register.pretty_value

            print(f'all_{register.name}{addr_list} = {value}{suffix}')
        except Exception as e:
          raise DeyeUtils.get_reraised_exception(e, f'Error while reading register {register.name}') from e

    for register in self.registers.read_write_registers:
      try:
        arg_name = f'set_{register.name}'
        if hasattr(args, arg_name):
          value = getattr(args, arg_name)
          if value is not None:
            if self.master_interactor is None:
              raise DeyeKnownException('You can write only to master inverter')

            await self._ensure_master_when_parallel_enabled()

            if isinstance(register.value, DeyeBaseEnum):
              val = register.value.parse(value)
              register.write(self.master_interactor, val)
            else:
              register.write(self.master_interactor, value)

            await self.master_interactor.write_registers_to_inverter()

            addr_list = ' ' + str(register.addresses) if args.print_addresses else ''
            suffix = f' {register.suffix}'.rstrip()

            if isinstance(register.value, DeyeBaseEnum):
              value = str(register.value)
            else:
              value = register.pretty_value

            print(f'{self.master_interactor.name}_{register.name}{addr_list} = {value}{suffix}')
      except Exception as e:
        raise DeyeUtils.get_reraised_exception(e, f'Error while writing register {register.name}') from e

  def enqueue_registers(self, args: argparse.Namespace, loggers: List[DeyeLogger]):
    for logger in loggers:
      try:
        interactor = DeyeModbusInteractorAsync(
          logger = logger,
          socket_timeout = args.connection_timeout,
          caching_time = args.caching_time,
          verbose = args.verbose_output,
          wait_bg_tasks = True,
        )
        self.interactors.append(interactor)
        if interactor.is_master:
          self.master_interactor = interactor
      except Exception as e:
        raise DeyeUtils.get_reraised_exception(e, f'Error while creating DeyeModbusInteractor({logger.name})') from e

    for interactor in self.interactors:
      for register in self.get_registers_to_process(args):
        try:
          register.enqueue(interactor)
        except Exception as e:
          raise DeyeUtils.get_reraised_exception(
            e, f'Error while enqueue register {register.name} to interactor {interactor.name}') from e

  def get_registers_to_process(self, args: argparse.Namespace) -> List[DeyeRegister]:
    result = []

    if args.get_all:
      result.extend(self.registers.all_registers)

    if args.get_all_read_only:
      result.extend(self.registers.read_only_registers)

    if args.get_all_read_write:
      result.extend(self.registers.read_write_registers)

    all_registers = self.registers.all_registers

    for register in all_registers:
      arg_name = f'get_{register.name}'
      value = getattr(args, arg_name)
      if value:
        result.append(register)

    if args.test:
      result.extend(self.registers.test_registers)

    return result

  async def process_registers(self):
    tasks: List[asyncio.Task[None]] = []

    try:
      # Enqueue and create tasks for all interactors
      for interactor in self.interactors:
        try:
          # Create an asyncio task for the interactor's processing logic
          # Using create_task starts execution immediately in the event loop
          coro = interactor.process_enqueued_registers()
          task = asyncio.create_task(coro, name = interactor.name)

          tasks.append(task)
        except Exception as e:
          raise DeyeUtils.get_reraised_exception(
            e,
            f'{type(self).__name__}: error while processing enqueued '
            f'registers {interactor.name}',
          ) from e

      if not tasks:
        return

      # Wait for all interactor tasks with a global timeout
      try:
        # asyncio.gather aggregates results and raises the first exception encountered
        await asyncio.wait_for(
          asyncio.gather(*tasks, return_exceptions = True),
          timeout = 10.0,
        )
      except asyncio.TimeoutError:
        # Identify which interactors failed to respond in time
        unfinished = [t.get_name() for t in tasks if not t.done()]

        # Cancel pending tasks to avoid background leaks
        for t in tasks:
          if not t.done():
            t.cancel()

        raise TimeoutError(f"Some interactors timed out: {', '.join(unfinished)}")
      except Exception as e:
        # Propagation of errors occurred during register processing
        raise DeyeUtils.get_reraised_exception(e, f'{type(self).__name__}: error while reading registers') from e

      # Check results after gather is finished
      for task in tasks:
        # Important: Check if task is NOT cancelled before calling .exception()
        if task.cancelled():
          continue

        exc = task.exception()

        # Reraise with context so we know which inverter failed
        if isinstance(exc, Exception):
          interactor_name = task.get_name()
          raise DeyeUtils.get_reraised_exception(
            exc,
            f"{type(self).__name__}: interactor '{interactor_name}' failed",
          ) from exc
    finally:
      # Mandatory cleanup to prevent background task leaks
      pending = [t for t in tasks if not t.done()]
      for t in pending:
        t.cancel()

      if pending:
        # Give the loop a chance to finish cancellation of tasks
        await asyncio.gather(*pending, return_exceptions = True)

  async def _ensure_master_when_parallel_enabled(self) -> None:
    if self.master_interactor is None:
      raise DeyeKnownException(f"{type(self).__name__}: need to set master inverter before write register")

    # Read parallel mode from the master inverter before applying changes
    register = self.registers.parallel_mode_register
    register.enqueue(self.master_interactor)

    await self.master_interactor.process_enqueued_registers()

    register.read([self.master_interactor])

    self.master_interactor.clear_enqueued_registers()

    if not isinstance(register.value, DeyeParallelModeData):
      # Raise immediately when register value has an unexpected type
      raise DeyeValueException(
        f"{type(self).__name__}: unexpected parallel mode register value type: {type(register.value).__name__}")

    if register.value.enabled and register.value.mode != DeyeParallelMode.master:
      raise DeyeValueException(f"{type(self).__name__}: parallel mode is enabled, "
                               f"but master inverter is in mode '{register.value.mode.name}'")

  def disconnect(self):
    for interactor in self.interactors:
      try:
        interactor.disconnect()
      except Exception as e:
        raise DeyeUtils.get_reraised_exception(e, f'Error while disconnecting {interactor.name}') from e

import asyncio
import random
import logging

from typing import Any, List, Optional
from datetime import datetime, timedelta

from deye.src.loggers.deye_logger import DeyeLogger
from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.enum.deye_base_enum import DeyeBaseEnum
from deye.src.registers.read_only.cost.today_energy_cost_register import TodayEnergyCostRegister
from deye.src.registers.read_only.cost.total_energy_cost_register import TotalEnergyCostRegister
from deye.src.registers.read_only.float_deye_register import FloatDeyeRegister
from deye.src.registers.read_only.int_deye_register import IntDeyeRegister
from deye.src.registers.read_only.long_float_deye_register import LongFloatDeyeRegister
from deye.src.registers.read_only.signed_float_deye_register import SignedFloatDeyeRegister
from deye.src.registers.read_only.signed_int_deye_register import SignedIntDeyeRegister
from deye.src.registers.read_only.sum_deye_register import SumDeyeRegister
from deye.src.registers.read_only.system_time_diff_deye_register import SystemTimeDiffDeyeRegister
from deye.src.registers.read_only.temperature_deye_register import TemperatureDeyeRegister
from deye.src.registers.read_write.system_time_writable_deye_register import SystemTimeWritableDeyeRegister
from deye.src.registers.read_write.time_of_use.time_of_use_int_writable_deye_register import TimeOfUseIntWritableDeyeRegister
from deye.src.utils.deye_utils import DeyeUtils

class DeyeRegisterRandomValue:
  def __init__(
    self,
    register: DeyeRegister,
    value: Any,
    values: List[int],
  ) -> None:
    self.register = register
    self.value = value
    self.values = values

class DeyeTestHelper:
  test_success_str = "All tests passed"

  unsigned_max_value = 2**16 - 1
  signed_max_value = 2**15 - 1
  signed_min_value = -signed_max_value
  unsigned_long_max_value = 2**32 - 1

  log = logging.getLogger()

  @staticmethod
  def get_random_by_register_type(
    register: DeyeRegister,
    randoms: Optional[List[DeyeRegisterRandomValue]] = None,
  ) -> Optional[DeyeRegisterRandomValue]:
    """
    Generate a random value for a given Deye register, suitable for testing or simulation.

    This function handles various types of Deye registers, including:
      - Enumerations (DeyeBaseEnum)
      - Standard floats (FloatDeyeRegister, SignedFloatDeyeRegister)
      - Long floats (LongFloatDeyeRegister, LongFloatSplittedDeyeRegister)
      - Integers (IntDeyeRegister, SignedIntDeyeRegister)
      - Temperature registers (TemperatureDeyeRegister)
      - System time registers (SystemTimeWritableDeyeRegister)
      - Registers that cannot be written (SystemTimeDiffDeyeRegister returns None)

    The function generates random values within valid ranges for each register type,
    applying scaling factors, register offsets, and value rounding as needed.

    For example:
      - Float and signed float registers are scaled and rounded according to the register's `scale`.
      - Long float registers are split into two 16-bit registers if needed.
      - System time registers generate a random datetime between 2000-01-01 and the current time,
        returning both a formatted string and the inverter-compatible integer list.

    Args:
        register (DeyeRegister): The register object for which a random value is to be generated.

    Returns:
        Optional[DeyeRegisterRandomValue]:
            - A DeyeRegisterRandomValue object containing:
                * `value`: the generated Python value (int, float, enum, or datetime string)
                * `starting_address`: the register's address in the inverter
                * `values`: a list of integer register values ready to be written
            - None if the register type cannot be written (e.g., SystemTimeDiffDeyeRegister).
    """
    rnd = randoms or []

    if isinstance(register.value, DeyeBaseEnum):
      return DeyeTestHelper._handle_enum_register(register)

    elif isinstance(register, TotalEnergyCostRegister):
      return DeyeTestHelper._handle_total_energy_cost_register(register, rnd)

    elif isinstance(register, TodayEnergyCostRegister):
      return DeyeTestHelper._handle_today_energy_cost_register(register, rnd)

    elif isinstance(register, LongFloatDeyeRegister):
      return DeyeTestHelper._handle_long_float_register(register)

    elif isinstance(register, TemperatureDeyeRegister):
      return DeyeTestHelper._handle_temperature_register(register)

    elif isinstance(register, SignedFloatDeyeRegister):
      return DeyeTestHelper._handle_signed_float_register(register)

    elif isinstance(register, FloatDeyeRegister):
      return DeyeTestHelper._handle_float_register(register)

    elif isinstance(register, TimeOfUseIntWritableDeyeRegister):
      return DeyeTestHelper._handle_time_of_use_int_register(register)

    elif isinstance(register, SystemTimeDiffDeyeRegister):
      return DeyeTestHelper._handle_system_time_diff_writable_register(register, rnd)

    elif isinstance(register, SignedIntDeyeRegister):
      return DeyeTestHelper._handle_signed_int_register(register)

    elif isinstance(register, IntDeyeRegister):
      return DeyeTestHelper._handle_int_register(register)

    elif isinstance(register, SystemTimeWritableDeyeRegister):
      return DeyeTestHelper._handle_system_time_writable_register(register)

    elif isinstance(register, SumDeyeRegister):
      return DeyeTestHelper._handle_sum_register(register, rnd)

    return None

  @staticmethod
  def _handle_enum_register(register: DeyeRegister) -> Optional[DeyeRegisterRandomValue]:
    if isinstance(register.value, DeyeBaseEnum):
      values = [v for v in type(register.value) if v.value >= 0]
      value = random.choice(values)
      return DeyeRegisterRandomValue(register, value, [value.value])
    return None

  @staticmethod
  def _handle_long_float_register(register: LongFloatDeyeRegister) -> DeyeRegisterRandomValue:
    max_val = DeyeTestHelper.unsigned_long_max_value // register.scale
    val = int(random.uniform(0, max_val)) / register.scale
    values = DeyeUtils.to_long_register_values(val, register.scale, len(register.addresses))
    value = DeyeUtils.custom_round(val)
    return DeyeRegisterRandomValue(register, value, values)

  @staticmethod
  def _handle_temperature_register(register: TemperatureDeyeRegister) -> DeyeRegisterRandomValue:
    val = int(random.uniform(0, (DeyeTestHelper.unsigned_max_value + register.shift) / register.scale) * register.scale)
    value = DeyeUtils.custom_round((val + register.shift) / register.scale)
    return DeyeRegisterRandomValue(register, value, [val])

  @staticmethod
  def _handle_signed_float_register(register: SignedFloatDeyeRegister) -> DeyeRegisterRandomValue:
    val = int(
      random.uniform(DeyeTestHelper.signed_min_value / register.scale, DeyeTestHelper.signed_max_value / register.scale)
      * register.scale)
    value = DeyeUtils.custom_round(val / register.scale)
    return DeyeRegisterRandomValue(register, value, [DeyeUtils.to_unsigned(val)])

  @staticmethod
  def _handle_float_register(register: FloatDeyeRegister) -> DeyeRegisterRandomValue:
    val = int(random.uniform(0, DeyeTestHelper.unsigned_max_value / register.scale) * register.scale)
    value = DeyeUtils.custom_round(val / register.scale)
    return DeyeRegisterRandomValue(register, value, [val])

  @staticmethod
  def _handle_signed_int_register(register: SignedIntDeyeRegister) -> DeyeRegisterRandomValue:
    value = random.randint(DeyeTestHelper.signed_min_value, DeyeTestHelper.signed_max_value)
    return DeyeRegisterRandomValue(register, value, [DeyeUtils.to_unsigned(value)])

  @staticmethod
  def _handle_int_register(register: IntDeyeRegister) -> DeyeRegisterRandomValue:
    value = random.randint(0, DeyeTestHelper.unsigned_max_value)
    return DeyeRegisterRandomValue(register, value, [value])

  @staticmethod
  def _handle_time_of_use_int_register(register: TimeOfUseIntWritableDeyeRegister) -> DeyeRegisterRandomValue:
    values: List[int] = []
    for i in range(register.quantity):
      val = random.randint(0, DeyeTestHelper.unsigned_max_value)
      values.append(val)
    # Without rounding, small floating-point errors (e.g. 3.334999...)
    # cause inconsistent results, making random-based tests fail unpredictably.
    # Rounding to 2 decimals ensures stable, repeatable test outcomes.
    value = round(sum(values) / len(values))
    return DeyeRegisterRandomValue(register, DeyeUtils.custom_round(value), values)

  @staticmethod
  def _handle_system_time_diff_writable_register(
    register: SystemTimeDiffDeyeRegister,
    randoms: List[DeyeRegisterRandomValue],
  ) -> Optional[DeyeRegisterRandomValue]:
    rnd = DeyeTestHelper._get_random_by_register(register.system_time_register, randoms)
    if rnd is None:
      return None

    date = datetime.strptime(rnd.value, DeyeUtils.time_format_str)
    value = round((date - DeyeUtils.get_current_time()).total_seconds())
    return DeyeRegisterRandomValue(register, value, rnd.values)

  @staticmethod
  def _handle_system_time_writable_register(register: SystemTimeWritableDeyeRegister) -> DeyeRegisterRandomValue:
    # Get the current date and time
    now = datetime.now()
    # Define the start date (January 1, 2000)
    start = datetime(2000, 1, 1)

    # Compute total seconds between start and now
    delta_seconds = int((now - start).total_seconds())
    # Pick a random number of seconds within this range
    random_seconds = random.randint(0, delta_seconds)

    # Generate a random datetime by adding the random seconds to the start date
    random_dt = start + timedelta(seconds = random_seconds)

    # Convert datetime to a list of integers [year, month, day, hour, minute, second]
    # Year is offset by 2000 to match your `DeyeUtils.to_inv_time` format
    as_ints = [
      random_dt.year - 2000,
      random_dt.month,
      random_dt.day,
      random_dt.hour,
      random_dt.minute,
      random_dt.second,
    ]

    # Call your function to convert these integers into inverter-compatible values
    values = DeyeUtils.to_inv_time(as_ints)

    # Format datetime as a string
    datetime_str = random_dt.strftime(DeyeUtils.time_format_str)

    return DeyeRegisterRandomValue(register, datetime_str, values)

  @staticmethod
  def _handle_total_energy_cost_register(
    register: TotalEnergyCostRegister,
    randoms: List[DeyeRegisterRandomValue],
  ) -> Optional[DeyeRegisterRandomValue]:
    rnd = DeyeTestHelper._get_random_by_register(register.energy_register, randoms)
    if rnd is None:
      return None

    total_cost = 0.0
    energy = float(rnd.value)

    for en, cost in reversed(list(register.energy_costs.items())):
      delta = energy - en
      total_cost += delta * cost
      energy -= delta

    return DeyeRegisterRandomValue(register, DeyeUtils.custom_round(total_cost), rnd.values)

  @staticmethod
  def _handle_today_energy_cost_register(
    register: TodayEnergyCostRegister,
    randoms: List[DeyeRegisterRandomValue],
  ) -> Optional[DeyeRegisterRandomValue]:
    rnd = DeyeTestHelper._get_random_by_register(register.energy_register, randoms)
    if rnd is None:
      return None

    energy = float(rnd.value)
    value = energy * register.current_energy_cost
    return DeyeRegisterRandomValue(register, DeyeUtils.custom_round(value), rnd.values)

  @staticmethod
  def _handle_sum_register(
    register: SumDeyeRegister,
    randoms: List[DeyeRegisterRandomValue],
  ) -> DeyeRegisterRandomValue:
    values: List[float] = []

    for reg in register.nested_registers:
      rnd = DeyeTestHelper._get_random_by_register(reg, randoms)
      if rnd is None:
        raise ValueError(f"ERROR: nested register '{reg.name}' not found")

      values.append(float(rnd.value))
      DeyeTestHelper.log.info(f"Adding value for nested register '{reg.name}' "
                              f"with type {type(reg).__name__}: {rnd.value} {reg.suffix}")

    return DeyeRegisterRandomValue(register, DeyeUtils.custom_round(sum(values)), [])

  @staticmethod
  def get_random_by_register_value_type(register: DeyeRegister, skip_zero: bool = False) -> Optional[str]:
    if isinstance(register.value, int):
      return DeyeTestHelper._handle_int_value(register, skip_zero)

    elif isinstance(register.value, float):
      return DeyeTestHelper._handle_float_value(register, skip_zero)

    elif isinstance(register.value, DeyeBaseEnum):
      return DeyeTestHelper._handle_enum_value(register.value, skip_zero)

    elif isinstance(register.value, datetime):
      return DeyeTestHelper._handle_datetime_value()

    return None

  @staticmethod
  def _handle_int_value(register: DeyeRegister, skip_zero: bool) -> str:
    while True:
      value = round(random.uniform(register.min_value, register.max_value))
      if not skip_zero or value != 0:
        break
    return DeyeUtils.custom_round(value)

  @staticmethod
  def _handle_float_value(register: DeyeRegister, skip_zero: bool) -> str:
    while True:
      value = random.uniform(register.min_value, register.max_value)
      if not skip_zero or abs(value) > 0.1:
        break
    return DeyeUtils.custom_round(value, 1)

  @staticmethod
  def _handle_enum_value(value: DeyeBaseEnum, skip_zero: bool) -> str:
    start = 1 if skip_zero else 0
    values = [v for v in type(value) if v.value >= start]
    return str(random.choice(values))

  @staticmethod
  def _handle_datetime_value() -> str:
    start = datetime(2000, 1, 1)
    end = datetime.now()
    random_date = start + timedelta(seconds = random.randint(0, int((end - start).total_seconds())))
    return random_date.strftime(DeyeUtils.time_format_str)

  @staticmethod
  def _get_random_by_register(
    register: DeyeRegister,
    randoms: List[DeyeRegisterRandomValue],
  ) -> Optional[DeyeRegisterRandomValue]:
    for rnd in randoms:
      if rnd.register.name == register.name:
        return rnd
    return None

  @staticmethod
  def get_test_retry_timeout() -> int:
    from deye.src.loggers.deye_loggers import DeyeLoggers
    loggers = DeyeLoggers()
    return 5 + loggers.count * 2

  @staticmethod
  async def wait_for_solarman_servers_ready(
    loggers: List[DeyeLogger],
    timeout: float = 5,
  ) -> bool:
    """
    Wait until all solarman server ports for all loggers are open.
    """
    logger_tools = logging.getLogger()
    logger_tools.info(f"Waiting for {len(loggers)} solarman server(s) to be ready...")

    async def check_single_logger(deye_logger: DeyeLogger) -> bool:
      """
      Internal helper to check one specific logger with a timeout.
      """
      loop = asyncio.get_running_loop()
      start_time = loop.time()
      while loop.time() - start_time < timeout:
        try:
          # Try to open a connection to the specific logger's address and port
          _, writer = await asyncio.wait_for(
            asyncio.open_connection(
              deye_logger.address,
              deye_logger.port,
            ),
            timeout = 0.5,
          )
          writer.close()
          await writer.wait_closed()
          return True
        except (ConnectionRefusedError, OSError, asyncio.TimeoutError):
          await asyncio.sleep(0.2)

      logger_tools.error(
        f"Logger '{deye_logger.name}' ({deye_logger.address}:{deye_logger.port}) did not become ready.")
      return False

    # Run all checks concurrently
    results = await asyncio.gather(*(check_single_logger(logger) for logger in loggers))

    # Return True only if ALL loggers are ready
    if all(results):
      logger_tools.info("All solarman servers are ready!")
      return True

    return False

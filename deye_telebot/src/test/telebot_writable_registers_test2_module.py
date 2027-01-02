from typing import List

from common.utils.async_retry import async_retry
from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.enum.deye_base_enum import DeyeBaseEnum
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye_telebot.src.di.context.test_module_context import TestModuleContext
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule

class TelebotWritableRegistersTest2Module(TelebotBaseTestModule):
  """
  Module `TelebotWritableRegistersTest2Module` is a test suite for validating
  writable Deye registers via a testable Telegram bot using direct value commands.

  For each writable register, the following steps are performed:

  1. **Generate test value**:
    A random valid value is generated according to the register's type,
    skipping zero if required.

  2. **Send command with value via Telegram bot**:
    - Sends a command in the form `/register_name value`.
    - The bot processes the message without asking for the current value.

  3. **Verify server changes**:
    - Checks that the server registers are updated according to the sent values.
    - Raises an error if any writable register did not change as expected.
  """
  def __init__(
    self,
    context: TestModuleContext,
  ) -> None:
    super().__init__(context)
    self._test_users = context.test_users

  @property
  def description(self) -> str:
    return "writable registers test 2"

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    user = self._test_users.test_user1

    registers = DeyeRegisters()

    if not self._deye_loggers.is_test_loggers:
      self.error("Your loggers are not test loggers")

    self._bot.clear_messages()

    master_server = self.get_master_server(servers)

    master_server.clear_registers()
    master_server.clear_registers_status()

    processed_registers: List[DeyeRegister] = []

    # Process all registers except enum
    for register in registers.all_registers:
      if not register.can_write:
        continue

      if isinstance(register.value, DeyeBaseEnum):
        continue

      processed_registers.append(register)

      value = DeyeTestHelper.get_random_by_register_value_type(register, skip_zero = True)
      if value is None:
        self._logger.info(f"Skipping register '{register.name}' with type {type(register).__name__}")
        continue

      command = f"/{register.name} {value}"

      self._logger.info(f"Processing register '{register.name}' with value type {type(register.value).__name__}...")
      self._logger.info(f"Sending command '{command}'")

      await self.send_text(user, command)

    await self._check_results(master_server, processed_registers)

    # Process enum registers
    for register in registers.all_registers:
      if not register.can_write:
        continue

      if not isinstance(register.value, DeyeBaseEnum):
        continue

      value = DeyeTestHelper.get_random_by_register_value_type(register, skip_zero = True)
      if value is None:
        self._logger.info(f"Skipping register '{register.name}' with type {type(register).__name__}")
        continue

      command = f"/{register.name} {value}"

      self._logger.info(f"Processing register '{register.name}' with value type {type(register.value).__name__}...")
      self._logger.info(f"Sending command '{command}'")

      await self.send_text(user, command)

      await self.wait_for_text("Do you really want to change")
      await self.send_text(user, "yes")

      await self.wait_for_server_changes(master_server, register)
      await self.wait_for_text_regex(rf"{register.description}.+changed from .+ to ")

    self._logger.info("Seems all writable registers processed correctly")

  @async_retry(retries = 15, delay = 0.001, multiplier = 2.0, log_exception = False)
  async def _check_results(self, server: SolarmanTestServer, registers: List[DeyeRegister]) -> None:
    for register in registers:
      if not server.is_registers_written(
          register.address,
          register.quantity,
      ) or not self._bot.is_messages_contains_regex(rf".*{register.description}.+changed from.+to.+"):
        self._logger.error(f"Checking {register.name} - FAILED")
        self.error(f"No changes after writing '{register.name}'")
      else:
        self._logger.info(f"Checking {register.name} - OK")

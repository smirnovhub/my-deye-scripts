from typing import List

from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.enum.deye_base_enum import DeyeBaseEnum
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye_telebot.src.di.context.test_module_context import TestModuleContext
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule

class TelebotWritableRegistersTest1Module(TelebotBaseTestModule):
  """
  Module `TelebotWritableRegistersTest1Module` is a test suite for validating
  writable Deye registers via a testable Telegram bot.

  For each writable register, the following steps are performed:

  1. **Generate test value**:
    A random valid value is generated according to the register's type,
    skipping zero if required.

  2. **Simulate command via Telegram bot**:
    - Sends a command in the form `/register_name`.
    - Checks if the bot asks for the current value (prompt verification).

  3. **Send new value**:
    - Sends the generated value as a Telegram message.
    - Verifies that the server registers are updated.
    - Checks that the bot replies with a confirmation message reflecting the change.
  """
  def __init__(
    self,
    context: TestModuleContext,
  ) -> None:
    super().__init__(context)
    self._test_users = context.test_users

  @property
  def description(self) -> str:
    return "writable registers test 1"

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    if not self._deye_loggers.is_test_loggers:
      self.error("Your loggers are not test loggers")

    user = self._test_users.test_user1
    registers = DeyeRegisters()
    master_server = self.get_master_server(servers)

    for register in registers.all_registers:
      if not register.can_write:
        continue

      value = DeyeTestHelper.get_random_by_register_value_type(register, skip_zero = True)
      if value is None:
        self._logger.info(f"Skipping register '{register.name}' with type {type(register).__name__}")
        continue

      command = f"/{register.name}"

      self._logger.info(f"Processing register '{register.name}' with value type {type(register.value).__name__}...")
      self._logger.info(f"Sending command '{command}'")

      await self.send_text(user, command)
      await self.wait_for_text_regex(rf"Current.+{register.description}.+value.*Enter new value")

      await self.send_text(user, value)

      if isinstance(register.value, DeyeBaseEnum):
        await self.wait_for_text("Do you really want to change")
        await self.send_text(user, "yes")

      await self.wait_for_server_changes(master_server, register)
      await self.wait_for_text_regex(rf"{register.description}.+changed from .+ to ")

    self._logger.info("Seems all writable registers processed correctly")

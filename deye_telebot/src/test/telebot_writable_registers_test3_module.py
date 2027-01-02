from typing import List

from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.enum.deye_base_enum import DeyeBaseEnum
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye_telebot.src.di.context.test_module_context import TestModuleContext
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule

class TelebotWritableRegistersTest3Module(TelebotBaseTestModule):
  """
  Module `TelebotWritableRegistersTest3Module` is a test suite for validating
  writable Deye registers via a testable Telegram bot, specifically testing
  the case when the new value matches the current server value.

  For each writable register, the following steps are performed:

  1. **Generate and set random value on server**:
    - Generates a random value for the register using `get_random_by_register_type`.
    - Pre-sets this value on the master server so that the register already has it.

  2. **Send command with same value via Telegram bot**:
    - Sends a command in the form `/register_name value` where `value` equals
      the current server value.
    - The bot processes the message.

  3. **Verify bot response**:
    - Checks that the bot responds with a message indicating that the new value
      is the same as the old value and nothing changed.
    - Raises an error if no such confirmation message is found.
  """
  def __init__(
    self,
    context: TestModuleContext,
  ) -> None:
    super().__init__(context)
    self._test_users = context.test_users

  @property
  def description(self) -> str:
    return "writable registers test 3"

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    user = self._test_users.test_user1

    registers = DeyeRegisters()

    if not self._deye_loggers.is_test_loggers:
      self.error("Your loggers are not test loggers")

    master_server = self.get_master_server(servers)

    master_server.clear_registers()
    master_server.clear_registers_status()

    for register in registers.all_registers:
      if not register.can_write:
        continue

      random_value = DeyeTestHelper.get_random_by_register_type(register)
      if random_value is None:
        continue

      master_server.set_register_values(random_value.register.addresses, random_value.values)

      self._bot.clear_messages()

      value = str(random_value.value)

      command = f"/{register.name} {value}"

      if isinstance(random_value.value, DeyeBaseEnum):
        value = random_value.value.pretty

      self._logger.info(f"Processing register '{register.name}' with value type {type(register.value).__name__}...")
      self._logger.info(f"Sending command '{command}'")

      await self.send_text(user, command)

      suffix = f" {register.suffix}".rstrip()
      await self.wait_for_text(rf"New value ({value}{suffix}) is the same as old value. Nothing changed")

    self._logger.info("Seems all writable registers processed correctly")

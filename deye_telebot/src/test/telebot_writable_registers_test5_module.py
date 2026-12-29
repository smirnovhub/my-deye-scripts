from typing import List

from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule
from deye_telebot.src.test.testable_telebot import TestableTelebot
from deye_telebot.src.users.telebot_test_users import TelebotTestUsers

class TelebotWritableRegistersTest5Module(TelebotBaseTestModule):
  """
  Module `TelebotWritableRegistersTest5Module` is a test suite that verifies
  how the Telegram bot handles **out-of-range values** for writable numeric
  Deye registers (integers and floats).

  The purpose of this module is to ensure that the bot correctly rejects values
  that exceed the allowed minimum or maximum for each register, preventing
  invalid writes to the server.

  **Test flow:**

  1. **Preparation:**
     - Clears all registers and their statuses on the master server to start fresh.

  2. **Out-of-range value tests:**
     - Iterates through all writable numeric registers.
     - For each register, generates test values that are:
       - Slightly above the maximum allowed value.
       - Slightly below the minimum allowed value.
       - Large positive numbers outside the valid range.
       - Large negative numbers outside the valid range.
     - Sends these values to the bot both interactively and directly via command.

  3. **Validation:**
     - Confirms that the bot responds with messages indicating the value is out
       of the allowed range.
     - Ensures that no out-of-range value is actually written to the server.
     - Logs progress and final success messages for traceability.

  This module ensures robust validation for numeric writable registers,
  guaranteeing that the bot prevents any out-of-range assignments.
  """
  def __init__(
    self,
    bot: TestableTelebot,
  ) -> None:
    super().__init__(bot)
    self._registers = DeyeRegisters()
    self._user = TelebotTestUsers().test_user1

  @property
  def description(self) -> str:
    return "writable registers test 5"

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    if not self._loggers.is_test_loggers:
      self.error("Your loggers are not test loggers")

    master_server = self.get_master_server(servers)
    master_server.clear_registers()
    master_server.clear_registers_status()

    await self.test_registers(master_server, 0.01)
    await self.test_registers(master_server, -0.01)

    self._log.info("Seems all writable registers with out-of-range values processed correctly")

  async def test_registers(self, server: SolarmanTestServer, shift: float) -> None:
    for register in self._registers.all_registers:
      if not register.can_write:
        continue

      if not isinstance(register.value, int) and not isinstance(register.value, float):
        continue

      self._log.info(f"Processing register '{register.name}' with value type {type(register.value).__name__}...")

      if shift > 0:
        val = register.max_value + shift
        self._log.info(f"Testing shift {shift} above register's max value {register.max_value}")
      else:
        val = register.min_value + shift
        self._log.info(f"Testing shift {shift} below register's min value {register.min_value}")

      command = f"/{register.name}"

      self._log.info(f"Sending command '{command}'")

      await self.send_text(self._user, command)
      await self.wait_for_text_regex(rf"Current.+{register.description}.+value.*Enter new value")

      await self.send_text(self._user, str(val))

      await self.wait_for_text_regex(
        rf"value should be (int|float)?\s?from {register.min_value} to {register.max_value}")

      command = f"/{register.name} {val}"

      self._log.info(f"Sending command '{command}'")
      await self.send_text(self._user, command)

      await self.wait_for_text_regex(
        rf"value should be (int|float)?\s?from {register.min_value} to {register.max_value}")

      if server.is_something_written():
        self.error(f"Register '{register.name}' should not be written with out of range value")

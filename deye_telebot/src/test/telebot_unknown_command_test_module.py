import random
import string

from typing import List

from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye_telebot.src.di.context.test_module_context import TestModuleContext
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule

class TelebotUnknownCommandTestModule(TelebotBaseTestModule):
  """
  Module `TelebotUnknownCommandTestModule` is a test suite that verifies how
  the Telegram bot responds to **unknown or unsupported commands**.

  The goal of this module is to confirm that the bot consistently detects
  and reports unrecognized commands, whether they are random strings or names
  of non-writable registers.

  **Test flow:**

  1. **Random unknown commands:**
     - Repeatedly generates random strings composed of letters, digits, and underscores.
     - Sends each as a command (e.g., `/randomcommand`).
     - Confirms that the bot responds with a message indicating the command is unknown.
     - Repeats the test with an additional random parameter (e.g., `/randomcommand param`)
       to ensure the same behavior when extra text is included.

  2. **Non-writable register commands:**
     - Iterates through all available registers.
     - Selects those that are not writable.
     - Sends commands using their names both with and without additional parameters.
     - Checks that the bot treats such cases as unknown commands and responds accordingly.

  3. **Validation:**
     - Verifies that all responses correctly identify unsupported commands.
     - Logs detailed progress and completion messages for traceability.

  This module ensures that the bot reliably rejects all unrecognized inputs,
  maintaining predictable and user-friendly command handling behavior.
  """
  def __init__(
    self,
    context: TestModuleContext,
  ) -> None:
    super().__init__(context)
    self._test_users = context.test_users

  @property
  def description(self) -> str:
    return "unknown commands test"

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    user = self._test_users.test_user1

    if not self._deye_loggers.is_test_loggers:
      self.error("Your loggers are not test loggers")

    choices = string.ascii_letters + string.digits + "_"

    for i in range(5):
      command = "".join(random.choices(choices, k = 16))

      self._logger.info(f"Sending command '/{command}'")

      await self.send_text(user, f"/{command}")
      await self.wait_for_text_regex(rf"Unknown command: /.*{command}")

    for i in range(5):
      command = "".join(random.choices(choices, k = 16))
      param = "".join(random.choices(choices, k = 8))

      self._logger.info(f"Sending command '/{command} {param}'")

      await self.send_text(user, f"/{command} {param}")
      await self.wait_for_text_regex(rf"Unknown command: /.*{command}")

    self._logger.info("Testing non-writable registers as a command...")

    registers = DeyeRegisters()

    for register in registers.all_registers:
      if register.can_write:
        continue

      if register.name == registers.time_of_use_register.name:
        continue

      self._logger.info(f"Processing register '{register.name}' with value type {type(register.value).__name__}...")

      command = f"/{register.name}"

      self._logger.info(f"Sending command '{command}'")

      await self.send_text(user, command)
      await self.wait_for_text_regex(rf"Unknown command: /.*{register.name}")

      value = "".join(random.choices(string.ascii_letters, k = 8))
      command = f"/{register.name} {value}"

      self._logger.info(f"Sending command '{command}'")

      await self.send_text(user, command)
      await self.wait_for_text_regex(rf"Unknown command: /.*{register.name}")

    self._logger.info("Seems unknown commands processed correctly")

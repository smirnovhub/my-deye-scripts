import random

from typing import List

from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye_telebot.src.di.context.test_module_context import TestModuleContext
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule
from deye_telebot.src.users.telebot_user import TelebotUser

class TelebotUnauthorizedUserTestModule(TelebotBaseTestModule):
  """
  Module `TelebotUnauthorizedUserTestModule` verifies how the Telegram bot
  handles commands from **unauthorized users**.

  The goal is to confirm that all commands either trigger an access request or
  produce a clear "not authorized" message.

  **Test flow:**
  - Iterates through all registered bot commands.
  - Simulates a random fake user without access rights.
  - Sends each command to the bot.
  - Checks responses:
    - Access request command → bot confirms the access request.
    - Any other command → bot responds that the user is not authorized.

  This module ensures unauthorized users cannot execute commands and that
  access requests are handled correctly.
  """
  def __init__(
    self,
    context: TestModuleContext,
  ) -> None:
    super().__init__(context)

  @property
  def description(self) -> str:
    return "unauthorized user test"

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    if not self._deye_loggers.is_test_loggers:
      self.error("Your loggers are not test loggers")

    for command in self.get_all_registered_commands():
      user = TelebotUser(
        name = "Fake user",
        id = random.randint(1000, 9999),
      )

      self._logger.info(f"Sending command '/{command}' from user {user.id}")

      await self.send_text(user, f"/{command}")

      if command == TelebotMenuItem.start.command:
        await self.wait_for_text(f"Access requested for user {user.id}")
      else:
        await self.wait_for_text(f"User {user.id} is not authorized")

    self._logger.info("Seems unauthorized users processed correctly")

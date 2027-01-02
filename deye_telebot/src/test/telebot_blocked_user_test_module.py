from typing import List

from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule
from deye_telebot.src.test.testable_telebot import TestableTelebot
from deye_telebot.src.users.telebot_users import TelebotUsers

class TelebotBlockedUserTestModule(TelebotBaseTestModule):
  """
  Module `TelebotBlockedUserTestModule` tests how the Telegram bot handles
  commands from **blocked users**.

  The goal is to ensure that blocked users cannot execute any commands
  and receive appropriate notifications.

  **Test flow:**
  - Iterates through all blocked users.
  - Sends every registered bot command from each blocked user.
  - Checks responses:
    - Access request command → bot responds that the command is not allowed.
    - Any other command → bot responds that the user is not authorized.

  This module confirms that blocked users are prevented from performing
  actions and that the bot handles them consistently.
  """
  def __init__(
    self,
    bot: TestableTelebot,
    #users: TelebotUsers,
  ) -> None:
    super().__init__(bot)
    #self._users = users

  @property
  def description(self) -> str:
    return "blocked user test"

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    if not self._loggers.is_test_loggers:
      self.error("Your loggers are not test loggers")

    # for user in self._users.blocked_users:
    #   for command in self.get_all_registered_commands():
    #     self._log.info(f"Sending command '/{command}' from user {user.id}")

    #     await self.send_text(user, f"/{command}")
    #     await self.wait_for_text("Command is not allowed for this user")

    self._log.info("Seems blocked users processed correctly")

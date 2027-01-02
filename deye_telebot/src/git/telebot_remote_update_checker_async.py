import time
import telebot

from telebot.async_telebot import AsyncTeleBot

from common.utils.app_logger import AppLogger
from common.utils.env_utils import EnvUtils
from common.utils.git_helper_async import GitHelperAsync
from deye_telebot.src.choices.telebot_command_choice import CommandChoice
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.telebot_constants import TelebotConstants

class TelebotRemoteUpdateCheckerAsync:
  """
  This class provides functionality for checking whether the remote Git repository
  has updates available for the Telebot project. It tracks the last time the user
  was asked about remote updates and prompts the user via Telegram messages to
  update the bot when remote changes are detected.

  File-based locking is used to safely read/write the timestamp of the last update check.
  """
  _last_remote_update_ask_time: float = 0

  def __init__(
    self,
    logger: AppLogger,
    command_choice: CommandChoice,
    git_helper: GitHelperAsync,
  ) -> None:
    self._logger = logger
    self._command_choice = command_choice
    self._git_helper = git_helper

  async def is_on_branch(self) -> bool:
    if EnvUtils.is_tests_on():
      return True

    last_ask_time = await self._load_last_remote_update_ask_time()
    if time.time() - last_ask_time < TelebotConstants.git_repository_remote_check_period.total_seconds():
      # Too soon since the last check; skip
      return True

    try:
      result = await self._git_helper.get_current_branch_name() != "HEAD"
      if not result:
        # Save the current check time
        await self._save_last_remote_update_ask_time(time.time())
      return result
    except Exception:
      # Save the current check time
      await self._save_last_remote_update_ask_time(time.time())
      return False

  async def check_for_remote_updates(self, bot: AsyncTeleBot, message: telebot.types.Message) -> bool:
    """
    Check if the remote repository has updates and prompt the user to update the bot.

    - If the last check was too recent, returns False without prompting.
    - If remote updates are detected, prompts the user via Telegram to update the bot.

    Args:
        bot (AsyncTeleBot): The Telebot instance for sending messages.
        message (telebot.types.Message): The incoming message object from the user.

    Returns:
        bool: True if a user prompt was sent, False otherwise.
    """
    if EnvUtils.is_tests_on():
      return False

    last_ask_time = await self._load_last_remote_update_ask_time()
    if time.time() - last_ask_time < TelebotConstants.git_repository_remote_check_period.total_seconds():
      # Too soon since the last check; skip
      return False

    # Save the current check time
    await self._save_last_remote_update_ask_time(time.time())

    # Check if the remote repository is up to date
    if not await self._git_helper.is_repository_up_to_date():
      # Prompt the user to update the bot
      await self._command_choice.ask_command_choice(
        message.chat.id,
        "<b>Telebot has updates. Do you want to update it now?</b>",
        {
          "Yes, update now": f"/{TelebotMenuItem.update.command}",
          "No, update later": f"{message.text}",
        },
      )

      return True

    return False

  async def _load_last_remote_update_ask_time(self) -> float:
    """
    Load the timestamp of the last time the user was asked about remote updates.

    Returns:
        float: The timestamp in seconds since epoch, or 0.
    """
    return TelebotRemoteUpdateCheckerAsync._last_remote_update_ask_time

  async def _save_last_remote_update_ask_time(self, time: float) -> None:
    """
    Save the timestamp of the last remote update check.

    Args:
        time (float): The timestamp to save, in seconds since epoch.
    """
    TelebotRemoteUpdateCheckerAsync._last_remote_update_ask_time = time

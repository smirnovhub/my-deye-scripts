import time
import telebot

from telebot.async_telebot import AsyncTeleBot

from typing import Optional

from common.utils.app_logger import AppLogger
from common.utils.common_utils import CommonUtils
from common.utils.env_utils import EnvUtils
from common.utils.git_helper_async import GitHelperAsync
from deye_telebot.src.choices.countdown_with_cancel import CountdownWithCancel
from deye_telebot.src.choices.telebot_user_choices import UserChoices
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotLocalUpdateCheckerAsync:
  """
  This class provides functionality to check for local changes in the Git repository
  used by the Telebot project. It tracks the last time the user was asked about
  local updates and the last commit hash, and prompts the user via Telegram messages
  to restart the bot when local changes are detected.

  File-based locking is used to safely read/write state files.
  """
  _last_commit_hash: str = ""
  _last_local_update_ask_time: float = 0

  def __init__(
    self,
    git_helper: GitHelperAsync,
    logger: AppLogger,
    countdown: CountdownWithCancel,
    user_choices: UserChoices,
  ) -> None:
    self._git_helper = git_helper
    self._logger = logger
    self._countdown = countdown
    self._user_choices = user_choices

  async def check_for_local_updates(
    self,
    bot: AsyncTeleBot,
    chat_id: int,
    force: bool = False,
    message: Optional[telebot.types.Message] = None,
  ) -> bool:
    """
    Check if the local repository has changed and prompt the user to restart the bot.

    - If the last check was too recent, returns False without prompting.
    - If changes are detected, prompts the user via Telegram to restart the bot.

    Args:
        bot (AsyncTeleBot): The Telebot instance for sending messages.
        message (telebot.types.Message): The incoming message object from the user.

    Returns:
        bool: True if a user prompt was sent, False otherwise.
    """
    if EnvUtils.is_tests_on():
      return False

    if not force:
      last_ask_time = await self._load_last_local_update_ask_time()
      if time.time() - last_ask_time < TelebotConstants.git_repository_local_check_period.total_seconds():
        # Too soon since the last check; skip
        return False

    # Save the current check time
    await self._save_last_local_update_ask_time(time.time())

    # Check if the local repository changed since last run
    if await self._is_local_repository_changed():
      # Prompt the user to restart the bot to apply local changes
      options = [
        ButtonNode(text = "Yes, restart now"),
        ButtonNode(text = "No, restart later"),
      ]

      button = await self._user_choices.ask_choice(
        chat_id = chat_id,
        text = "The local repository has changed. "
        "For the changes to take effect, need to restart the bot. "
        "<b>Do you want to restart it now?</b>",
        options = options,
        accept_wrong_choice_from_user_input = True,
      )

      if "yes" in button.text.lower():
        await self._ask_for_restart(bot, chat_id)
      else:
        await bot.send_message(chat_id, "Restart cancelled")
        if message is not None:
          await TelebotUtils.forward_next(bot, message)

      return True

    return False

  async def update_last_commit_hash(self) -> None:
    """
    Update the saved commit hash file with the current HEAD commit hash.
    """
    hash = await self._git_helper.get_last_commit_hash()
    await self._save_last_commit_hash(hash)

  async def _ask_for_restart(self, bot: AsyncTeleBot, chat_id: int) -> None:
    """
    Prompt the user with a countdown and restart the bot automatically.

    Args:
        bot (AsyncTeleBot): The Telebot instance for sending messages.
        chat_id (int): The Telegram chat ID to send messages to.
    """
    result = await self._countdown.show_countdown(
      chat_id = chat_id,
      text = "Will restart in: ",
      seconds = 5,
    )

    if result:
      await bot.send_message(
        chat_id,
        f"{CommonUtils.clock_face_one_oclock} Restarting telebot...",
      )
      await TelebotUtils.stop_bot()
    else:
      await bot.send_message(
        chat_id,
        "Restart cancelled",
      )

  async def _is_local_repository_changed(self) -> bool:
    """
    Determine if the local repository has changed since the last saved commit hash.

    Returns:
        bool: True if the current commit hash differs from the last saved hash.
    """
    current_hash = await self._git_helper.get_last_commit_hash()
    last_hash = await self._load_last_commit_hash()
    return len(last_hash) > 0 and len(current_hash) > 0 and last_hash != current_hash

  async def _load_last_local_update_ask_time(self) -> float:
    """
    Load the timestamp of the last time the user was asked about local updates.

    Returns:
        float: The timestamp in seconds since epoch, or 0 if the file is empty.
    """
    return TelebotLocalUpdateCheckerAsync._last_local_update_ask_time

  async def _save_last_local_update_ask_time(self, time: float) -> None:
    """
    Save the timestamp of the last local update check.

    Args:
        time (float): The timestamp to save, in seconds since epoch.
    """
    TelebotLocalUpdateCheckerAsync._last_local_update_ask_time = time

  async def _load_last_commit_hash(self) -> str:
    """
    Load the last saved commit hash.

    Returns:
        str: The commit hash string.
    """
    return TelebotLocalUpdateCheckerAsync._last_commit_hash

  async def _save_last_commit_hash(self, hash: str) -> None:
    """
    Save the given commit hash.

    Args:
        hash (str): The commit hash to save.
    """
    TelebotLocalUpdateCheckerAsync._last_commit_hash = hash

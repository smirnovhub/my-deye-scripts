import telebot

from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from deye_telebot.src.choices.retry_choice import retry_choice
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler import TelebotMenuItemHandler
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotMenuItemHandlerAsync(TelebotMenuItemHandler, ABC):
  """
  Async base class for handling Telebot menu item commands, updates, and errors
  """
  def __init__(
    self,
    context: TelebotMenuContext,
  ) -> None:
    """
    Initialize the TelebotMenuItemHandlerAsync with bot, auth, update checkers, and logger

    Args:
        context (TelebotMenuContext): Shared context providing the dependencies
            required by the menu handler.
    """
    super().__init__(context)
    self.logger = context.logger
    self._local_update_checker = context.local_update_checker
    self._remote_update_checker = context.remote_update_checker
    self._user_choices = context.user_choices

  def register_handlers(self) -> None:
    """
    Register message handlers for the bot based on the command list

    The registered handler processes messages and handles exceptions
    including known and unknown errors
    """
    commands = [cmd.command for cmd in self.get_commands()]

    @self.bot.message_handler(commands = commands)
    async def handle(message: telebot.types.Message) -> None:
      await self._handle_async(message)

  async def _handle_async(self, message: telebot.types.Message) -> None:
    """
    Async processing pipeline
    """
    if not await self.is_authorized(message):
      return

    async with self.handle_errors_with_details(chat_id = message.chat.id):
      if await self.has_updates(message):
        return

      @retry_choice(user_choices = self._user_choices, chat_id = message.chat.id)
      async def process_with_retry() -> None:
        await self.process_message(message)

      await process_with_retry()

  @abstractmethod
  async def process_message(self, message: telebot.types.Message) -> None:
    """
    Process the incoming message for this command

    Must be implemented by subclasses

    Args:
        message (telebot.types.Message): The incoming message
    """
    pass

  async def has_updates(self, message: telebot.types.Message) -> bool:
    """
    Check for remote or local repository updates

    Args:
        message (telebot.types.Message): The incoming message

    Returns:
        bool: True if updates were found and reported, False otherwise
    """
    if message.from_user is None:
      return False

    # Skip checking update for non-admin users
    if not self.users.is_user_admin(message.from_user.id):
      return False

    # Skip checking update on update command
    if message.text and message.text.startswith(f"/{TelebotMenuItem.update.command}"):
      return False

    try:
      if not await self._remote_update_checker.is_on_branch():
        await self.bot.send_message(
          message.chat.id,
          "Update check skipped: the repository is not currently on a branch",
        )
        return False

      if await self._remote_update_checker.check_for_remote_updates(self.bot, message):
        return True

      if await self._local_update_checker.check_for_local_updates(
          self.bot,
          message.chat.id,
          force = False,
          message = message,
      ):
        return True
    except Exception as e:
      self.logger.exception("Error while checking for updates")
      await self.bot.send_message(
        message.chat.id,
        f"Error while checking for updates: {e}",
      )

    return False

  @asynccontextmanager
  async def handle_errors_with_details(self, chat_id: int) -> AsyncGenerator[None, None]:
    """
    Context manager to catch exceptions, log them, and send a rich error report with an attached zip archive

    Args:
        chat_id (int): Telegram chat ID to send the error report to
    """
    async with TelebotUtils.handle_errors_with_details(
        bot = self.bot,
        chat_id = chat_id,
        logger = self.logger,
    ):
      yield

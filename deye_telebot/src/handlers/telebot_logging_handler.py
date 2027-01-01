import os
import time
import telebot
import logging

from telebot.async_telebot import AsyncTeleBot
from telebot.asyncio_handler_backends import BaseMiddleware

from typing import Any, Optional
from datetime import datetime

from common.locker.deye_file_lock import DeyeFileLock
from deye.src.utils.deye_utils import DeyeUtils
from deye_telebot.src.handlers.telebot_base_handler import TelebotBaseHandler
from deye_telebot.src.telebot_utils import TelebotUtils
from deye_telebot.src.users.telebot_users_factory import TelebotUsersFactory

class TelebotLoggingMiddleware(BaseMiddleware):
  """
  Middleware to log incoming messages and callback queries
  """
  def __init__(self, handler: "TelebotLoggingHandler") -> None:
    """
    Initialize the middleware with a logging handler

    Args:
        handler (TelebotLoggingHandler): Handler used to write event logs
    """
    super().__init__()
    self.update_types = ["message", "callback_query"]
    self._handler = handler

  async def pre_process(self, message: Any, data: Any) -> None:
    """
    Log incoming message or callback query before handler execution

    Args:
        message (Any): Incoming Telegram update object
        data (Any): Middleware context data dictionary
    """
    start_time = time.perf_counter()

    try:
      if isinstance(message, telebot.types.Message):
        self._handler.log_message_event(message)
      elif isinstance(message, telebot.types.CallbackQuery):
        self._handler.log_callback_event(message)
    except Exception:
      logging.exception("Error while writing log")

    # Calculate execution time in milliseconds
    elapsed_ms = time.perf_counter() - start_time

    # Output to console or system log
    logging.info(f"Log write took {elapsed_ms:.3f}s")

  async def post_process(self, message: Any, data: Any, exception: Any) -> None:
    """
    Handle post-processing after handler execution

    Args:
        message (Any): Incoming Telegram update object
        data (Any): Middleware context data dictionary
        exception (Any): Exception raised during processing, if any
    """
    pass

class TelebotLoggingHandler(TelebotBaseHandler):
  """
  Handler that logs user messages and button presses to per-user files
  """
  KNOWN_USERS_MESSAGES_PATH = "logs/known_users"
  UNKNOWN_USERS_MESSAGES_PATH = "logs/unknown_users"

  def __init__(self, bot: AsyncTeleBot) -> None:
    """
    Initialize the logging handler and ensure log directories exist

    Args:
        bot (AsyncTeleBot): The Telegram bot instance
    """
    self._bot = bot
    data_dir = TelebotUtils.get_data_dir()
    self._known_users_messages_path = os.path.join(data_dir, self.KNOWN_USERS_MESSAGES_PATH)
    self._unknown_users_messages_path = os.path.join(data_dir, self.UNKNOWN_USERS_MESSAGES_PATH)
    self._max_file_size = 1024 * 1024 * 1
    self._users = TelebotUsersFactory.create()

    DeyeUtils.ensure_dir_exists(self._known_users_messages_path)
    DeyeUtils.ensure_dir_exists(self._unknown_users_messages_path)

  def register_handlers(self) -> None:
    """
    Register the logging middleware on the bot instance
    """
    # Register logging middleware on AsyncTeleBot instance
    self._bot.setup_middleware(TelebotLoggingMiddleware(self))

  def log_message_event(self, message: telebot.types.Message) -> None:
    """
    Log an incoming text or command message event

    Args:
        message (telebot.types.Message): Incoming Telegram message
    """
    self._log_event(
      user = message.from_user,
      event_type = "send_message",
      content = repr(message.text),
    )

  def log_callback_event(self, call: telebot.types.CallbackQuery) -> None:
    """
    Log an inline keyboard callback query event

    Args:
        call (telebot.types.CallbackQuery): Incoming callback query

    Raises:
        TypeError: If `call.message` is not a `telebot.types.Message`
    """
    if not isinstance(call.message, telebot.types.Message):
      raise TypeError(f"Message type should be {telebot.types.Message.__name__}")

    if call.data is None:
      return

    button = TelebotUtils.get_inline_button_by_data(call.message, call.data)
    button_text = button.text if button is not None else "Unknown"

    self._log_event(
      user = call.from_user,
      event_type = "press_button",
      content = f"text = {button_text!r}, data = {call.data!r}",
    )

  def _log_event(
    self,
    user: Optional[telebot.types.User],
    event_type: str,
    content: str,
  ) -> None:
    """
    Write and rotate a log entry for the given user

    Args:
        user (Optional[telebot.types.User]): Telegram user who triggered the event
        event_type (str): Event label written to the log
        content (str): Formatted event payload
    """
    if user is None:
      return

    first_name = user.first_name if user and user.first_name else "None"
    last_name = user.last_name if user and user.last_name else "None"

    name = f"{first_name} {last_name}".strip() if (first_name or last_name) else "None"

    if self._users.is_user_allowed(user.id):
      self._log_to_file(
        file_path = self._known_users_messages_path,
        user_id = user.id,
        user_name = name,
        type = event_type,
        message = content,
      )

      self._trim_file(
        file_path = self._known_users_messages_path,
        trim_size = self._max_file_size,
        user_id = user.id,
      )
    else:
      self._log_to_file(
        file_path = self._unknown_users_messages_path,
        user_id = user.id,
        user_name = name,
        type = event_type,
        message = content,
      )

      self._trim_file(
        file_path = self._unknown_users_messages_path,
        trim_size = self._max_file_size,
        user_id = user.id,
      )

  def _log_to_file(
    self,
    file_path: str,
    user_id: int,
    user_name: str,
    type: str,
    message: str,
  ) -> None:
    """
    Append a timestamped log line to the user's log file under an exclusive lock

    Args:
        file_path (str): Directory containing the user log file
        user_id (int): Telegram user ID
        user_name (str): Formatted user display name
        type (str): Event type label
        message (str): Event payload text
    """
    file_name = os.path.join(file_path, f"{user_id}.txt")
    with open(file_name, "a+", encoding = "utf-8") as f:
      try:
        # Acquire exclusive lock for writing
        DeyeFileLock.flock(f, DeyeFileLock.LOCK_EX)

        now = datetime.now()
        milliseconds = int(now.microsecond / 1000)
        now_str = f"{now.strftime(DeyeUtils.time_format_str)}.{milliseconds:03d}"

        f.write(f"[{now_str}] [{user_id}] [{user_name}] [{type}] [{message}]\n")
        f.flush()
      finally:
        DeyeFileLock.flock(f, DeyeFileLock.LOCK_UN)

  def _trim_file(
    self,
    file_path: str,
    trim_size: int,
    user_id: int,
  ) -> None:
    """
    Trim the user's log file to the allowed size when it grows past the threshold

    Args:
        file_path (str): Directory containing the user log file
        trim_size (int): Target retained size in bytes
        user_id (int): Telegram user ID
    """
    file_name = os.path.join(file_path, f"{user_id}.txt")
    if not os.path.exists(file_name):
      return

    # Wait while file increases up to 30 percent and then trim
    max_size = int(trim_size * 1.3)
    file_size = os.path.getsize(file_name)

    if file_size <= max_size:
      return # trimming not needed

    logging.warning(f"Trimming log file {file_name} from {file_size} to {trim_size}")

    with open(file_name, "rb+") as f:
      try:
        # Acquire exclusive lock for writing
        DeyeFileLock.flock(f, DeyeFileLock.LOCK_EX)

        # Move to position where last max_size bytes start
        f.seek(-trim_size, os.SEEK_END)
        data = f.read()

        # Rewrite file with only last max_size bytes
        f.seek(0)
        f.write(data)
        f.truncate()
      finally:
        # Always release lock
        DeyeFileLock.flock(f, DeyeFileLock.LOCK_UN)

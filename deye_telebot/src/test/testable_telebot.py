import re
import sys
import telebot

from telebot.async_telebot import AsyncTeleBot

from dataclasses import dataclass
from typing import Any, List, Optional, Union

from common.utils.app_logger import AppLogger
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.test.telebot_fake_test_message import TelebotFakeTestMessage

@dataclass
class MessageTestData:
  text: str
  reply_markup: Optional[telebot.types.InlineKeyboardMarkup]

class TestableTelebot(AsyncTeleBot):
  """
  A test-friendly subclass of `AsyncTeleBot` for unit testing and
  simulating Telegram bot behavior without sending real messages.

  This class overrides message sending, editing, and deletion methods to:
    - Log actions instead of performing network calls.
    - Store sent message texts internally for test assertions.
    - Provide simple fake responses mimicking Telegram API objects.

  Features
  --------
  - `messages`: a list of all message texts sent during testing.
  - `clear_messages()`: clears the stored messages.
  - `is_messages_contains(text)`: checks if any sent message contains the given text.
  - `is_messages_contains_regex(pattern)`: checks if any sent message matches a regex pattern.
  - Overrides `send_message`, `send_photo`, `send_document`, `send_audio`, `send_video`
    to avoid real network calls while logging actions.
  - Overrides `edit_message_text`, `edit_message_reply_markup`, `delete_message`,
    `answer_callback_query` for test-friendly logging and return values.

  Notes
  -----
  - Intended solely for testing and development; does not communicate with Telegram.
  - `TelebotFakeTestMessage` is used to simulate `Message` objects returned by `send_message`.
  """
  def __init__(
    self,
    token: str,
    logger: AppLogger,
    deye_helper: TelebotDeyeHelper,
  ) -> None:
    super().__init__(token)
    self._logger = logger
    self._deye_helper = deye_helper
    self._messages: List[MessageTestData] = []

  def clear_messages(self) -> None:
    self._messages.clear()

  def is_messages_empty(self) -> bool:
    return len(self._messages) == 0

  def is_messages_contains(self, text: str) -> bool:
    text_lower = text.lower()
    for message in self._messages:
      if text_lower in message.text:
        return True
    return False

  def is_messages_contains_regex(self, pattern: str) -> bool:
    for message in self._messages:
      if re.search(pattern, message.text, flags = re.IGNORECASE | re.DOTALL):
        return True
    return False

  def get_undo_data_regex(self, pattern: str) -> Optional[str]:
    for message in self._messages:
      if message.reply_markup is None:
        continue

      if not re.search(pattern, message.text, flags = re.IGNORECASE | re.DOTALL):
        continue

      for keyboards in message.reply_markup.keyboard:
        for keyboard in keyboards:
          if keyboard.text == TelebotConstants.undo_button_name:
            return keyboard.callback_data

    return None

  def get_buttons_data_regex(self, pattern: str) -> Optional[List[str]]:
    for message in self._messages:
      if not re.search(pattern, message.text, flags = re.IGNORECASE | re.DOTALL):
        continue

      if not message.reply_markup:
        return []

      result: List[str] = []
      for keyboards in message.reply_markup.keyboard:
        for keyboard in keyboards:
          if keyboard.callback_data:
            result.append(keyboard.callback_data)

      return result

    return None

  async def set_my_commands(self, *args: Any, **kwargs: Any) -> bool:
    self._logger.info(f"[set_my_commands] {self.get_args(*args, **kwargs)}")
    return True

  async def set_chat_menu_button(self, *args: Any, **kwargs: Any) -> bool:
    self._logger.info(f"[set_chat_menu_button] {self.get_args(*args, **kwargs)}")
    return True

  # Just for logging
  async def process_new_messages(self, new_messages: List[telebot.types.Message], *args: Any, **kwargs: Any) -> None:
    for message in new_messages:
      self._logger.info(f"[process_new_messages] {self.get_args(*args, json = message.json, **kwargs)}")
    await super().process_new_messages(new_messages)

  # Just for logging
  async def process_new_callback_query(self, new_callback_queries: List[telebot.types.CallbackQuery], *args: Any,
                                       **kwargs: Any) -> None:
    for callback_query in new_callback_queries:
      self._logger.info(f"[process_new_callback_query] {self.get_args(*args, data = callback_query.data, **kwargs)}")
    await super().process_new_callback_query(new_callback_queries)

  async def send_message(
    self,
    chat_id: Union[int, str, None],
    text: str,
    *args: Any,
    **kwargs: Any,
  ) -> telebot.types.Message:
    if chat_id is None:
      raise ValueError("chat_id is None")

    self._logger.info(f"[send_message] {self.get_args(*args, chat_id = chat_id, text = text, **kwargs)}")

    reply_markup = kwargs.get("reply_markup")
    reply_markup = reply_markup if isinstance(reply_markup, telebot.types.InlineKeyboardMarkup) else None
    self._messages.append(MessageTestData(text.lower(), reply_markup))

    return TelebotFakeTestMessage.make(text = text, chat_id = chat_id)

  async def send_photo(self, *args: Any, **kwargs: Any) -> telebot.types.Message:
    self._logger.info("[send_photo]")
    return TelebotFakeTestMessage.make(text = "text")

  async def send_document(self, *args: Any, **kwargs: Any) -> telebot.types.Message:
    self._logger.info(f"[send_document] {self.get_args(*args, **kwargs)}")
    return TelebotFakeTestMessage.make(text = "text")

  async def send_audio(self, *args: Any, **kwargs: Any) -> telebot.types.Message:
    self._logger.info(f"[send_audio] {self.get_args(*args, **kwargs)}")
    return TelebotFakeTestMessage.make(text = "text")

  async def send_video(self, *args: Any, **kwargs: Any) -> telebot.types.Message:
    self._logger.info(f"[send_video] {self.get_args(*args, **kwargs)}")
    return TelebotFakeTestMessage.make(text = "text")

  async def send_media_group(self, *args: Any, **kwargs: Any) -> List[telebot.types.Message]:
    self._logger.info(f"[send_media_group] {self.get_args(*args, **kwargs)}")
    return []

  async def edit_message_text(self, *args: Any, **kwargs: Any) -> Union[telebot.types.Message, bool]:
    self._logger.info(f"[edit_message_text] {self.get_args(*args, **kwargs)}")
    return False

  async def edit_message_reply_markup(self, *args: Any, **kwargs: Any) -> Union[telebot.types.Message, bool]:
    self._logger.info(f"[edit_message_reply_markup] {self.get_args(*args, **kwargs)}")
    return True

  async def delete_message(self, *args: Any, **kwargs: Any) -> bool:
    self._logger.info(f"[delete_message] {self.get_args(*args, **kwargs)}")
    return True

  async def answer_callback_query(self, *args: Any, **kwargs: Any) -> bool:
    self._logger.info(f"[answer_callback_query] {self.get_args(*args, **kwargs)}")
    return True

  async def get_updates(self, *args: Any, **kwargs: Any) -> List[telebot.types.Update]:
    self._logger.info(f"[get_updates] {self.get_args(*args, **kwargs)}")
    return []

  async def infinity_polling(self, *args: Any, **kwargs: Any) -> None:
    self._logger.info(f"[infinity_polling] {self.get_args(*args, **kwargs)}")

  async def polling(self, *args: Any, **kwargs: Any) -> None:
    self._logger.info(f"[polling] {self.get_args(*args, **kwargs)}")

  def get_args(self, *args: Any, **kwargs: Any) -> str:
    """
    Return all arguments (positional and keyword) as a readable string.
    Each argument (positional or keyword) starts on a new line.
    Complex objects are formatted using debug_str().
    """
    parts = []

    def fmt(value: Any) -> str:
      """Format a value for logging."""
      s = self._deye_helper.get_object_as_str(value)
      # Replace literal "\n" with actual newline
      if isinstance(value, str):
        return s.replace(r"\n", "\n")
      return s

    # If a single positional argument is a dict and no kwargs, treat as kwargs
    if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
      kwargs = args[0]
      args = ()

    # Format positional arguments
    for i, arg in enumerate(args):
      parts.append(f"{i}: {fmt(arg)}")

    # Format keyword arguments
    for k, v in kwargs.items():
      parts.append(f"{k} = {fmt(v)}")

    # Join everything with newline
    text = ",\n".join(parts)

    return text.encode(sys.stdout.encoding, errors = "ignore").decode(sys.stdout.encoding)

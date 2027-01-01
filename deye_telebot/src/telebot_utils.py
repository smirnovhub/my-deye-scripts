import asyncio
import html
import io
import json
import os
import signal
import telebot
import traceback
import logging
import zipfile
import types

from telebot.async_telebot import AsyncTeleBot

from datetime import timedelta
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator, Callable
from typing import Any, Dict, List, Optional, Sequence

from common.utils.common_utils import CommonUtils
from common.utils.env_utils import EnvUtils
from deye_telebot.src.navigator.buttons.button_style import ButtonStyle
from deye_telebot.src.navigator.buttons.telebot_buttons import BreakButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.telebot_constants import TelebotConstants

class TelebotUtils:
  @staticmethod
  def get_data_dir() -> str:
    log_name = EnvUtils.get_log_name()
    return TelebotConstants.data_dir.format(log_name)

  @staticmethod
  def get_inline_button_by_data(
    message: telebot.types.Message,
    button_data: str,
  ) -> Optional[telebot.types.InlineKeyboardButton]:
    """
    Retrieve an InlineKeyboardButton from a message by its callback_data.

    :param message: The Telegram message containing the inline keyboard
    :param button_data: The callback_data of the button to search for
    :return: The InlineKeyboardButton if found, otherwise None
    """
    # Get the reply_markup (inline keyboard) from the message
    markup = message.reply_markup
    if markup is None:
      return None

    # Iterate through each row of buttons in the keyboard
    for row in markup.keyboard:
      # Iterate through each button in the row
      for btn in row:
        # Check if the button's callback_data matches the requested data
        if btn.callback_data == button_data:
          return btn

    return None

  @staticmethod
  def get_inline_button_by_text(
    message: telebot.types.Message,
    button_text: str,
  ) -> Optional[telebot.types.InlineKeyboardButton]:
    """
    Retrieve an InlineKeyboardButton from a message by its text.

    :param message: The Telegram message containing the inline keyboard
    :param button_text: The text of the button to search for
    :return: The InlineKeyboardButton if found, otherwise None
    """
    markup = message.reply_markup
    if markup is None:
      return None

    for row in markup.keyboard:
      for btn in row:
        if btn.text == button_text:
          return btn

    return None

  @staticmethod
  async def remove_message(bot: AsyncTeleBot, chat_id: int, message_id: int) -> None:
    """
    Safely remove a message.

    :param bot: TeleBot instance
    :param chat_id: Chat ID where the message was sent
    :param message_id: ID of the message to update
    """
    try:
      await bot.delete_message(chat_id, message_id)
    except Exception:
      pass

  @staticmethod
  async def remove_inline_buttons(bot: AsyncTeleBot, chat_id: int, message_id: int) -> None:
    """
    Safely remove inline buttons from a message.

    :param bot: TeleBot instance
    :param chat_id: Chat ID where the message was sent
    :param message_id: ID of the message to update
    """
    try:
      await bot.edit_message_reply_markup(
        chat_id = chat_id,
        message_id = message_id,
        reply_markup = None,
      )
    except Exception:
      # Ignore errors (e.g., already removed, message deleted, not modified)
      pass

  @staticmethod
  async def remove_message_with_delay(
    bot: AsyncTeleBot,
    chat_id: int,
    message_id: int,
    delay: float,
  ) -> None:
    """
    Schedule removal of a message after a delay.

    :param bot: TeleBot instance
    :param chat_id: Chat ID where the message was sent
    :param message_id: ID of the message
    :param delay: Time in seconds before removing buttons
    """
    async def delayed_task() -> None:
      try:
        await asyncio.sleep(delay)
        await TelebotUtils.remove_message(bot, chat_id, message_id)
      except asyncio.CancelledError:
        raise
      except Exception:
        pass

    asyncio.create_task(delayed_task())

  @staticmethod
  async def remove_inline_buttons_with_delay(
    bot: AsyncTeleBot,
    chat_id: int,
    message_id: int,
    delay: timedelta,
  ) -> None:
    """
    Schedule removal of inline buttons from a message after a delay.

    :param bot: TeleBot instance
    :param chat_id: Chat ID where the message was sent
    :param message_id: ID of the message
    :param delay: Time in seconds before removing buttons
    """
    async def delayed_task() -> None:
      try:
        await asyncio.sleep(delay.total_seconds())
        await TelebotUtils.remove_inline_buttons(bot, chat_id, message_id)
      except asyncio.CancelledError:
        raise
      except Exception:
        pass

    asyncio.create_task(delayed_task())

  @staticmethod
  def get_keyboard_for_buttons(
    buttons: Sequence[ButtonNode],
    data_prefix: str = "",
    max_per_row: int = -1,
  ) -> telebot.types.InlineKeyboardMarkup:
    """
    Build an inline keyboard where:
      - buttons is a list of ButtonNode objects,
      - button.text is button text,
      - button.data is callback_data string.
    Buttons are arranged in rows with up to max_per_row buttons each.
    """
    keyboard = telebot.types.InlineKeyboardMarkup()
    row: List[telebot.types.InlineKeyboardButton] = []

    for button in buttons:
      # Check for row break in either text or data
      if BreakButtonNode.row_break_str in (button.text, button.data):
        # Commit the current row (if not empty) and start a new one
        if row:
          keyboard.row(*row)
          row = []
        continue

      if button.data.startswith("/"):
        callback_data = button.data
      else:
        callback_data = data_prefix + str(button.id)

      btn = telebot.types.InlineKeyboardButton(
        text = button.text,
        callback_data = callback_data,
        style = button.style.name if button.style != ButtonStyle.default else None,
      )

      row.append(btn)

      # Commit row if it's full
      if len(row) == max_per_row:
        keyboard.row(*row)
        row = []

    # Add remaining buttons in the last row
    if row:
      keyboard.row(*row)

    return keyboard

  @staticmethod
  def get_response_message(response_text: str) -> str:
    """
    Extract 'result' or 'detail' from the JSON response and always return a string.
    """
    try:
      # Check if the response body is valid JSON
      data: Dict[str, Any] = json.loads(response_text)

      # If the response is a list or not a dictionary, we can't access keys
      if not isinstance(data, dict):
        return str(data)

      # Priority: 'result' -> 'detail' -> empty string
      # We use str() to ensure the return type is always a string
      if "result" in data and data["result"] is not None:
        return str(data["result"])

      if "detail" in data and data["detail"] is not None:
        return str(data["detail"])

      return str(data)
    except ValueError:
      # Fallback if the body is not valid JSON (e.g., empty or HTML)
      return "Wrong json response"

  @staticmethod
  def make_prefix_filter(prefix: str) -> Callable[[Any], bool]:
    """
    Creates a prefix filter function for use with TeleBot handlers.

    The returned function checks whether the received object is a
    `CallbackQuery` with non-empty `data` or a `Message` with non-empty
    `text` starting with the specified prefix string. Useful for registering
    handlers for commands or callback payloads with distinct prefixes.

    Args:
        prefix (str): The prefix that `data` or `text` must start with
            (e.g., "/").

    Returns:
        A filter function compatible with `func=...` handler registration
        that returns True when the matching field starts with the given
        prefix.
    """
    def filter_func(obj: Any) -> bool:
      if isinstance(obj, telebot.types.CallbackQuery):
        return bool(obj.data and obj.data.startswith(prefix))
      if isinstance(obj, telebot.types.Message):
        return bool(obj.text and obj.text.startswith(prefix))
      return False

    return filter_func

  @staticmethod
  async def forward_next(bot: AsyncTeleBot, message: telebot.types.Message) -> bool:
    is_forward = message.forward_from_chat is not None and message.forward_from_chat.username is not None
    # Forward new commands or forwarded message to the bot
    if is_forward or (message.text and message.text.startswith("/")):
      asyncio.create_task(bot.process_new_messages([message]))
      return True
    return False

  @staticmethod
  @asynccontextmanager
  async def handle_errors_with_details(
    bot: AsyncTeleBot,
    chat_id: int,
    logger: Optional[logging.Logger] = None,
  ) -> AsyncGenerator[None, None]:
    """Context manager to catch exceptions, log them, and send a rich error report with an attached zip archive."""
    try:
      yield
    except Exception as e:
      tb_str = traceback.format_exc()
      log = logger or logging.getLogger()
      log.error(tb_str)

      # Create an in-memory zip archive containing the full traceback
      zip_buffer = io.BytesIO()

      with zipfile.ZipFile(
          zip_buffer,
          "w",
          zipfile.ZIP_DEFLATED,
      ) as zip_file:
        zip_file.writestr("stacktrace.txt", tb_str)

      zip_buffer.seek(0)

      # Wrap the buffer into InputFile for Telegram transmission
      document = telebot.types.InputFile(
        file = zip_buffer,
        file_name = "stacktrace.zip",
      )

      exc_str = str(e).strip()
      title = exc_str if exc_str else "An error occurred"

      # Send the zip archive as a document first
      await bot.send_document(
        chat_id = chat_id,
        document = document,
        caption = f"{CommonUtils.large_red_circle_emoji} {title}",
      )

  @staticmethod
  async def monitor_hanging_tasks(interval: int) -> None:
    """Periodically check and log pending asyncio tasks and coroutine chains."""
    while True:
      await asyncio.sleep(interval)

      # Collect all tasks except the current monitor task itself
      current_task = asyncio.current_task()
      other_tasks = [t for t in asyncio.all_tasks() if t is not current_task]

      if other_tasks:
        header = f"=== ASYNCIO PENDING TASKS (TOTAL: {len(other_tasks)}) ==="
        separator = "-" * len(header)
        footer = "=" * len(header)

        logging.warning(header)
        for index, task in enumerate(other_tasks, start = 1):
          if index > 1:
            logging.warning(separator)

          buf = io.StringIO()
          task.print_stack(file = buf)
          chain = TelebotUtils._format_coroutine_chain(task = task)
          logging.warning(f"TASK #{index}: {task}\n{buf.getvalue().strip()}\nCoroutine chain:\n{chain}")

        logging.warning(footer)

  @staticmethod
  def _format_coroutine_chain(*, task: asyncio.Task[object]) -> str:
    # Walk nested coroutine frames down to the active await point
    lines: list[str] = []
    coro: Optional[object] = task.get_coro()
    depth = 0

    while coro is not None:
      if isinstance(coro, types.CoroutineType):
        frame = coro.cr_frame
        if frame is not None:
          lines.append(f"  [{depth}] {frame.f_code.co_filename}:{frame.f_lineno} in {frame.f_code.co_name}")
        coro = coro.cr_await
        depth += 1
      elif isinstance(coro, types.GeneratorType):
        frame = coro.gi_frame
        if frame is not None:
          lines.append(f"  [{depth}] {frame.f_code.co_filename}:{frame.f_lineno} in {frame.f_code.co_name}")
        coro = coro.gi_yieldfrom
        depth += 1
      else:
        lines.append(f"  [{depth}] {type(coro).__name__}: {coro!r}")
        break

    return "\n".join(lines) if lines else "  <no active coroutine chain>"

  @staticmethod
  # Simple and safe way for HTML parse_mode
  def escape_html(text: str) -> str:
    # This replaces &, <, and > with &amp;, &lt;, and &gt;
    return html.escape(text)

  @staticmethod
  async def stop_bot() -> None:
    """
    Gracefully stops the running TeleBot instance and terminates the process.
    """
    await asyncio.sleep(1)
    signal.raise_signal(signal.SIGINT)
    await asyncio.sleep(30)
    # Exit will never fire if bot has stopped in right way
    os._exit(1)

import asyncio
import html
import logging
import time
import telebot
import functools

from typing import Any, Awaitable, Callable, List, Type
from typing import Optional, ParamSpec, Tuple, TypeVar

from deye_telebot.src.choices.telebot_user_choices import UserChoices
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import CancelButtonNode

P = ParamSpec("P")
R = TypeVar("R")

def retry_choice(
  bot: Any,
  chat_id: int,
  retry_text: str = "Retry",
  retry_delay: float = 1.5,
  exceptions: Tuple[Type[Exception], ...] = (Exception, ),
  logger: Optional[logging.Logger] = None,
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[Optional[R]]]]:
  """
  Retry an asynchronous callable interactively by asking the user via Telegram buttons.

  Args:
    bot: Telegram bot instance passed to UserChoices.ask_choice.
    chat_id: Target chat ID where the retry confirmation prompt is sent.
    retry_text: Label of the button that triggers another attempt.
    exceptions: Tuple of exception types that prompt a retry choice.
    logger: Optional logger instance; defaults to the wrapped function's module logger.

  Returns:
    A decorator returning the wrapped result on success, or None if the user cancels.
  """
  def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[Optional[R]]]:
    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> Optional[R]:
      log = logger or logging.getLogger(func.__module__)
      attempt = 0
      prompt_message: Optional[telebot.types.Message] = None
      retry_clicked_at: Optional[float] = None

      while True:
        if retry_clicked_at is not None and retry_delay > 0:
          # Wait until at least retry_delay seconds have passed since the retry click
          remaining = retry_delay - (time.monotonic() - retry_clicked_at)
          if remaining > 0:
            await asyncio.sleep(remaining)
          retry_clicked_at = None

        try:
          return await func(*args, **kwargs)
        except exceptions as exc:
          attempt += 1

          log.exception(f"Interactive retry caught exception in {func.__qualname__} "
                        f"for chat {chat_id} on attempt #{attempt}")

          # Log before prompting so interactive retries and failures remain visible in telemetry.
          log.warning(f"Interactive retry prompt #{attempt} for {func.__qualname__} "
                      f"in chat {chat_id} after error: {exc}")

          options: List[ButtonNode] = [
            ButtonNode(text = retry_text),
            CancelButtonNode(),
          ]

          button, prompt_message = await UserChoices.ask_choice_with_message(
            bot = bot,
            chat_id = chat_id,
            text = html.escape(str(exc)),
            options = options,
            initial_message = prompt_message,
          )

          # Return None instead of re-raising when the user declines to retry.
          if button.text != retry_text:
            log.info(f"Interactive retry cancelled for {func.__qualname__} "
                     f"in chat {chat_id} after {attempt} prompt(s) (choice: {button.text!r})")
            return None

          retry_clicked_at = time.monotonic()

    return wrapper

  return decorator

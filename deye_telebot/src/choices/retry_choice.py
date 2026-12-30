import html
import logging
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

      while True:
        try:
          return await func(*args, **kwargs)
        except exceptions as exc:
          attempt += 1

          # Log before prompting so interactive retries and failures remain visible in telemetry.
          log.warning(f"Interactive retry prompt #{attempt} for {func.__qualname__} "
                      f"in chat {chat_id} after error: {exc}")

          options: List[ButtonNode] = [
            ButtonNode(text = retry_text),
            CancelButtonNode(),
          ]

          button = await UserChoices.ask_choice(
            bot = bot,
            chat_id = chat_id,
            text = html.escape(str(exc)),
            options = options,
          )

          # Return None instead of re-raising when the user declines to retry.
          if button.text != retry_text:
            log.info(f"Interactive retry cancelled for {func.__qualname__} "
                     f"in chat {chat_id} after {attempt} prompt(s) (choice: {button.text!r})")
            return None

    return wrapper

  return decorator

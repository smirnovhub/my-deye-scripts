import asyncio
import telebot

from typing import Any, Awaitable, Callable, Dict, Optional, Tuple

from telebot.async_telebot import AsyncTeleBot
from telebot.asyncio_handler_backends import BaseMiddleware, CancelUpdate

StepCallback = Callable[..., Awaitable[Any]]
StepEntry = Tuple[StepCallback, Tuple[Any, ...]]

class _StepMiddleware(BaseMiddleware):
  def __init__(self, step_manager: "TelebotAsyncStepManager") -> None:
    super().__init__()
    self.update_types = ["message"]
    self._step_manager = step_manager

  async def pre_process(self, message: Any, data: Any) -> Any:
    if not isinstance(message, telebot.types.Message):
      return

    if not message.chat:
      return

    chat_id = message.chat.id
    item = self._step_manager.pop_step_handler(chat_id)

    if item:
      callback, args = item
      # Run callback asynchronously in background without waiting
      asyncio.ensure_future(callback(message, *args))
      # Block other handlers
      return CancelUpdate()

  async def post_process(self, message: Any, data: Any, exception: Any) -> None:
    pass

class TelebotAsyncStepManager:
  """
  Instance-managed helper providing asynchronous equivalents for
  clear_step_handler_by_chat_id and register_next_step_handler.
  """
  def __init__(self, bot: AsyncTeleBot) -> None:
    self._bot = bot
    self._callbacks: Dict[int, StepEntry] = {}
    self._is_setup = False

  def setup(self) -> None:
    """Initializes the middleware on the bot instance once."""
    if self._is_setup:
      return

    self._bot.setup_middleware(_StepMiddleware(self))
    self._is_setup = True

  def clear_step_handler_by_chat_id(self, chat_id: int) -> None:
    self._callbacks.pop(chat_id, None)

  def pop_step_handler(self, chat_id: int) -> Optional[StepEntry]:
    return self._callbacks.pop(chat_id, None)

  def register_next_step_handler(
    self,
    message: telebot.types.Message,
    callback: StepCallback,
    *args: Any,
  ) -> None:
    if not message.chat:
      return

    chat_id = message.chat.id
    self._callbacks[chat_id] = (callback, args)

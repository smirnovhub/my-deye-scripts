import asyncio
import telebot

from dataclasses import dataclass
from typing import Dict, Optional

from telebot.async_telebot import AsyncTeleBot

from deye_telebot.src.telebot_async_step_manager import TelebotAsyncStepManager
from deye_telebot.src.telebot_utils import TelebotUtils

@dataclass
class ProgressState:
  text: str
  message: telebot.types.Message
  running: bool
  animation_task: Optional[asyncio.Task] = None

class TelebotProgressMessage:
  def __init__(
    self,
    bot: AsyncTeleBot,
    async_step_manager: TelebotAsyncStepManager,
  ) -> None:
    self._bot = bot
    self._async_step_manager = async_step_manager
    self._states: Dict[int, ProgressState] = {}

  async def show(self, chat_id: int, text: str) -> None:
    """
    Show the progress message in the given chat and start animation.
    """
    if chat_id in self._states:
      await self.hide(chat_id)

    message = await self._bot.send_message(
      chat_id = chat_id,
      text = text,
      parse_mode = "HTML",
    )

    state = ProgressState(
      text = text,
      message = message,
      running = True,
    )
    self._states[chat_id] = state

    # Start animation task bound to this specific chat state
    state.animation_task = asyncio.create_task(self._animate(chat_id))

    # Register next step handler using the injected step manager
    self._async_step_manager.clear_step_handler_by_chat_id(chat_id)
    self._async_step_manager.register_next_step_handler(message, self._on_user_response)

  async def _animate(self, chat_id: int) -> None:
    """
    Internal method: runs asynchronously and updates the message text every half second.
    """
    state = self._states.get(chat_id)
    if state is None:
      return

    dots: int = 1
    count: int = 0
    while count < 15 and state.running and self._states.get(chat_id) is state:
      try:
        await asyncio.sleep(0.5)
        if not state.running or self._states.get(chat_id) is not state:
          break

        text: str = state.text + ("." * dots)
        await self._bot.edit_message_text(
          text = text,
          chat_id = chat_id,
          message_id = state.message.message_id,
          parse_mode = "HTML",
        )
        dots = (dots + 1) % 4
        count += 1
      except asyncio.CancelledError:
        raise
      except Exception:
        pass

    try:
      if state.running and self._states.get(chat_id) is state:
        await self._bot.edit_message_text(
          text = f"{state.text}...",
          chat_id = chat_id,
          message_id = state.message.message_id,
          parse_mode = "HTML",
        )
    except Exception:
      pass

  async def _on_user_response(self, message: telebot.types.Message) -> None:
    """
    Internal method: called when the user sends the next message.
    Automatically hides the progress message for that chat.
    """
    if not message.chat:
      return

    await self.hide(message.chat.id)
    await TelebotUtils.forward_next(self._bot, message)

  async def hide(self, chat_id: int) -> None:
    """
    Stop the animation and delete the progress message for the given chat.
    Safe to call multiple times.
    """
    state = self._states.pop(chat_id, None)
    if state is None:
      return

    state.running = False

    task = state.animation_task
    if task is not None and not task.done():
      task.cancel()
      try:
        await task
      except asyncio.CancelledError:
        pass

    state.animation_task = None

    try:
      await TelebotUtils.remove_message_with_delay(
        bot = self._bot,
        chat_id = chat_id,
        message_id = state.message.message_id,
        delay = 0.5,
      )
    except Exception:
      pass

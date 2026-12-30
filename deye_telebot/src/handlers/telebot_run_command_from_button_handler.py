import asyncio
import telebot

from telebot.async_telebot import AsyncTeleBot

from deye_telebot.src.handlers.telebot_base_handler import TelebotBaseHandler
from deye_telebot.src.telebot_async_step_manager import TelebotAsyncStepManager
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.telebot_fake_message import TelebotFakeMessage
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotRunCommandFromButtonHandler(TelebotBaseHandler):
  def __init__(self, bot: AsyncTeleBot) -> None:
    self.bot = bot

  def register_handlers(self) -> None:
    """
    Registers a global callback handler that will intercept all button clicks.

    If the callback_data starts with '/', it will be interpreted as a bot command
    and executed using process_new_messages().
    Otherwise, the callback will be handled as a normal inline button.
    """
    @self.bot.callback_query_handler(func = TelebotUtils.make_prefix_filter("/"))
    async def handle(call: telebot.types.CallbackQuery) -> None:
      # Run callback answering in the background to avoid blocking execution
      asyncio.create_task(self.bot.answer_callback_query(call.id))

      if not isinstance(call.message, telebot.types.Message):
        raise TypeError(f"Message type should be {telebot.types.Message.__name__}")

      if call.data:
        # If callback_data looks like a command (starts with '/'),
        # we create a fake Message object that contains this command.
        fake_message = TelebotFakeMessage(
          call.message, # original message object
          call.data, # command text (e.g. "/status")
          call.from_user, # user who clicked the button
        )

        await TelebotUtils.remove_inline_buttons_with_delay(
          bot = self.bot,
          chat_id = call.message.chat.id,
          message_id = call.message.message_id,
          delay = TelebotConstants.buttons_remove_delay,
        )

        TelebotAsyncStepManager.clear_step_handler_by_chat_id(call.message.chat.id)

        # Send the fake message into TeleBot's processing pipeline
        # This way, the command handler will process it normally
        await TelebotUtils.forward_next(self.bot, fake_message)

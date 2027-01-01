import asyncio
import telebot

from telebot.async_telebot import AsyncTeleBot

from deye_telebot.src.handlers.telebot_base_handler import TelebotBaseHandler
from deye_telebot.src.telebot_async_step_manager import TelebotAsyncStepManager
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.telebot_fake_message import TelebotFakeMessage
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotRunCommandFromButtonHandler(TelebotBaseHandler):
  """
  Handler for executing bot commands triggered from inline keyboard buttons
  """
  def __init__(self, bot: AsyncTeleBot) -> None:
    """
    Initialize the handler with a bot instance

    Args:
        bot (AsyncTeleBot): The Telegram bot instance
    """
    self.bot = bot

  def register_handlers(self) -> None:
    """
    Register a callback handler for buttons whose payload starts with '/'

    Converts matching callback queries into fake messages and forwards them
    to the command processing pipeline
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

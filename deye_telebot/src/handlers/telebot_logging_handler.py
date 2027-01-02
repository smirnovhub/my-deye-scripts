from telebot.async_telebot import AsyncTeleBot

from deye_telebot.src.handlers.telebot_base_handler import TelebotBaseHandler
from deye_telebot.src.handlers.telebot_logging_middleware import TelebotLoggingMiddleware

class TelebotLoggingHandler(TelebotBaseHandler):
  """
  Handler that registers the logging middleware on the bot
  """
  def __init__(
    self,
    bot: AsyncTeleBot,
    middleware: TelebotLoggingMiddleware,
  ) -> None:
    """
    Initialize the logging handler

    Args:
        bot (AsyncTeleBot): The Telegram bot instance
        logging_middleware (TelebotLoggingMiddleware): Middleware for logging updates
    """
    self._bot = bot
    self._middleware = middleware

  def register_handlers(self) -> None:
    """
    Register the logging middleware on the bot instance
    """
    # Register logging middleware on AsyncTeleBot instance
    self._bot.setup_middleware(self._middleware)

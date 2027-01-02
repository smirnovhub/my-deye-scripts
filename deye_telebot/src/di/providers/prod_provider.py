from collections.abc import AsyncIterator
from dishka import Provider, Scope, provide

from telebot.async_telebot import AsyncTeleBot

from common.utils.env_utils import EnvUtils
from deye_telebot.src.di.app_logger import AppLogger
from deye_telebot.src.users.telebot_real_users import TelebotRealUsers
from deye_telebot.src.users.telebot_users import TelebotUsers

class ProdProvider(Provider):
  scope = Scope.APP

  @provide
  async def async_telebot(
    self,
    logger: AppLogger,
  ) -> AsyncIterator[AsyncTeleBot]:
    logger.info("Creating bot...")

    token = EnvUtils.get_telegram_bot_api_token()
    bot = AsyncTeleBot(token = token)

    logger.info("Bot created")

    try:
      yield bot
    finally:
      try:
        logger.info("Closing bot session...")
        await bot.close_session()
      except Exception:
        logger.exception("Failed to close bot session")

  @provide
  def telebot_users(self) -> TelebotUsers:
    return TelebotRealUsers()

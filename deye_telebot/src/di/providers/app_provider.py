from collections.abc import AsyncIterator
from dishka import Provider, Scope, provide, provide_all, alias

from telebot.async_telebot import AsyncTeleBot

from common.utils.env_utils import EnvUtils
from common.utils.git_helper_async import GitHelperAsync
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye_telebot.mytelebot import MyTelebot
from deye_telebot.src.di.app_logger import AppLogger
from deye_telebot.src.git.telebot_local_update_checker_async import TelebotLocalUpdateCheckerAsync
from deye_telebot.src.git.telebot_remote_update_checker_async import TelebotRemoteUpdateCheckerAsync
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.telebot_auth_helper import TelebotAuthHelper
from deye_telebot.src.test.testable_telebot import TestableTelebot
from deye_telebot.src.users.telebot_real_users import TelebotRealUsers
from deye_telebot.src.users.telebot_test_users import TelebotTestUsers
from deye_telebot.src.users.telebot_users import TelebotUsers

class AppProvider(Provider):
  scope = Scope.APP

  services = provide_all(
    AppLogger,
    GitHelperAsync,
    MyTelebot,
    TelebotAuthHelper,
    TelebotDeyeHelper,
    TelebotLocalUpdateCheckerAsync,
    TelebotRemoteUpdateCheckerAsync,
  )

  @provide
  async def async_telebot(
    self,
    logger: AppLogger,
    deye_helper: TelebotDeyeHelper,
  ) -> AsyncIterator[AsyncTeleBot]:
    logger.info("Creating bot...")

    if EnvUtils.is_tests_on():
      token = EnvUtils.get_telegram_bot_api_test_token()
      bot: AsyncTeleBot = TestableTelebot(
        token = token,
        deye_helper = deye_helper,
      )
    else:
      token = EnvUtils.get_telegram_bot_api_token()
      bot = AsyncTeleBot(token = token)

    logger.info("Bot created")

    try:
      yield bot
    finally:
      try:
        logger.info("Closing bot sessinn...")
        await bot.close_session()
      except Exception:
        logger.exception("Failed to close bot session")

  testable_telebot = alias(
    source = AsyncTeleBot,
    provides = TestableTelebot,
  )

  @provide
  def telebot_users(self) -> TelebotUsers:
    if EnvUtils.is_tests_on():
      return TelebotTestUsers()
    return TelebotRealUsers()

  @provide
  def deye_loggers(self) -> DeyeLoggers:
    return DeyeLoggers()

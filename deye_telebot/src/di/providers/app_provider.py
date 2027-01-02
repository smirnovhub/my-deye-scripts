from dishka import Provider, Scope, provide, provide_all

from common.utils.git_helper_async import GitHelperAsync
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye_telebot.mytelebot import MyTelebot
from deye_telebot.src.di.app_logger import AppLogger
from deye_telebot.src.git.telebot_local_update_checker_async import TelebotLocalUpdateCheckerAsync
from deye_telebot.src.git.telebot_remote_update_checker_async import TelebotRemoteUpdateCheckerAsync
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.telebot_auth_helper import TelebotAuthHelper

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
  def deye_loggers(self) -> DeyeLoggers:
    return DeyeLoggers()

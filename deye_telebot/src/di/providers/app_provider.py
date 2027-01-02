from dishka import Provider, Scope, alias, provide, provide_all

from common.utils.app_logger import AppLogger
from common.utils.git_helper_async import GitHelperAsync
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye_telebot.mytelebot import MyTelebot
from deye_telebot.src.choices.countdown_with_cancel import CountdownWithCancel
from deye_telebot.src.choices.telebot_advanced_choice import AdvancedChoice
from deye_telebot.src.choices.telebot_command_choice import CommandChoice
from deye_telebot.src.choices.telebot_sequential_choices import SequentialChoices
from deye_telebot.src.choices.telebot_user_choices import UserChoices
from deye_telebot.src.di.telebot_app_logger import TelebotAppLogger
from deye_telebot.src.git.telebot_local_update_checker_async import TelebotLocalUpdateCheckerAsync
from deye_telebot.src.git.telebot_remote_update_checker_async import TelebotRemoteUpdateCheckerAsync
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.telebot_auth_helper import TelebotAuthHelper

class AppProvider(Provider):
  scope = Scope.APP

  services = provide_all(
    AdvancedChoice,
    CommandChoice,
    CountdownWithCancel,
    GitHelperAsync,
    MyTelebot,
    SequentialChoices,
    TelebotAppLogger,
    TelebotAuthHelper,
    TelebotDeyeHelper,
    TelebotLocalUpdateCheckerAsync,
    TelebotRemoteUpdateCheckerAsync,
    UserChoices,
  )

  app_logger = alias(
    source = TelebotAppLogger,
    provides = AppLogger,
  )

  @provide
  def deye_loggers(self) -> DeyeLoggers:
    return DeyeLoggers()

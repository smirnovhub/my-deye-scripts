from dataclasses import dataclass

from telebot.async_telebot import AsyncTeleBot

from common.utils.app_logger import AppLogger
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye_telebot.src.choices.telebot_command_choice import CommandChoice
from deye_telebot.src.choices.telebot_user_choices import UserChoices
from deye_telebot.src.git.telebot_local_update_checker_async import TelebotLocalUpdateCheckerAsync
from deye_telebot.src.git.telebot_remote_update_checker_async import TelebotRemoteUpdateCheckerAsync
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.telebot_auth_helper import TelebotAuthHelper
from deye_telebot.src.users.telebot_users import TelebotUsers

@dataclass
class TelebotMenuContext:
  bot: AsyncTeleBot
  logger: AppLogger
  users: TelebotUsers
  auth_helper: TelebotAuthHelper
  local_update_checker: TelebotLocalUpdateCheckerAsync
  remote_update_checker: TelebotRemoteUpdateCheckerAsync
  deye_loggers: DeyeLoggers
  deye_helper: TelebotDeyeHelper
  user_choices: UserChoices
  command_choice: CommandChoice

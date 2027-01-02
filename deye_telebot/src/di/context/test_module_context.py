from dataclasses import dataclass

from deye.src.loggers.deye_loggers import DeyeLoggers
from deye_telebot.src.di.app_logger import AppLogger
from deye_telebot.src.test.testable_telebot import TestableTelebot
from deye_telebot.src.users.telebot_test_users import TelebotTestUsers
from deye_telebot.src.users.telebot_users import TelebotUsers

@dataclass
class TestModuleContext:
  bot: TestableTelebot
  users: TelebotUsers
  test_users: TelebotTestUsers
  logger: AppLogger
  deye_loggers: DeyeLoggers

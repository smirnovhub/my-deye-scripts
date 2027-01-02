from dataclasses import dataclass

from telebot.async_telebot import AsyncTeleBot

from common.utils.app_logger import AppLogger
from deye_telebot.src.telebot_async_step_manager import TelebotAsyncStepManager

@dataclass
class NavigatorContext:
  bot: AsyncTeleBot
  logger: AppLogger
  async_step_manager: TelebotAsyncStepManager

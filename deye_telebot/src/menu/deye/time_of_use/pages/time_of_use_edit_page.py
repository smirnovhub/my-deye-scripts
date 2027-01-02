import telebot

from enum import Enum
from typing import Any, Union

from common.utils.app_logger import AppLogger
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye_telebot.src.menu.deye.time_of_use.pages.buttons.time_of_use_ask_data import TimeOfUseAskData
from deye_telebot.src.menu.deye.time_of_use.pages.buttons.time_of_use_bottom_buttons import TimeOfUseBottomButtons
from deye_telebot.src.menu.deye.time_of_use.pages.buttons.time_of_use_schedule_buttons import TimeOfUseScheduleButtons
from deye_telebot.src.menu.deye.time_of_use.pages.buttons.time_of_use_week_buttons import TimeOfUseWeekButtons
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_page_type import TimeOfUsePageType
from deye_telebot.src.menu.deye.time_of_use.time_of_use_data_holder import TimeOfUseDataHolder
from deye_telebot.src.menu.deye.time_of_use.time_of_use_helper import TimeOfUseHelper
from deye_telebot.src.navigator.telebot_navigation_page import TelebotNavigationPage
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class TimeOfUseEditPage(TelebotNavigationPage):
  def __init__(
    self,
    logger: AppLogger,
    tou_data_holder: TimeOfUseDataHolder,
    deye_loggers: DeyeLoggers,
  ) -> None:
    super().__init__(logger)
    self._tou_data_holder = tou_data_holder
    self._deye_loggers = deye_loggers
    self._ask_data = TimeOfUseAskData()

  @property
  def page_type(self) -> Enum:
    return TimeOfUsePageType.edit

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return "Time of Use schedule:"

  async def on_navigate(
    self,
    navigator: TelebotPageNavigator,
    **kwargs: Any,
  ) -> None:
    self._ask_data.reset()

  def create_buttons(self) -> None:
    week_buttons = TimeOfUseWeekButtons(self._tou_data_holder)
    schedule_buttons = TimeOfUseScheduleButtons(self._tou_data_holder)

    bottom_buttons = TimeOfUseBottomButtons(
      tou_data_holder = self._tou_data_holder,
      deye_loggers = self._deye_loggers,
      ask_data = self._ask_data,
    )

    week_buttons.create_buttons(page = self)
    schedule_buttons.create_buttons(page = self)
    bottom_buttons.create_buttons(
      page = self,
      can_save = schedule_buttons.is_data_correct,
    )

  def get_goodbye_message(self) -> Union[str, telebot.types.InputRichMessage]:
    return TimeOfUseHelper.get_time_of_use_as_rich_message(
      self._tou_data_holder.tou_original_data,
      suffx = "cancel",
    )

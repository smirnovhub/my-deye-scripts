import re
import telebot

from enum import Enum
from typing import Union

from common.utils.app_logger import AppLogger
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_page_type import TimeOfUsePageType
from deye_telebot.src.menu.deye.time_of_use.time_of_use_data_holder import TimeOfUseDataHolder
from deye_telebot.src.menu.deye.time_of_use.time_of_use_helper import TimeOfUseHelper
from deye_telebot.src.navigator.buttons.button_style import ButtonStyle
from deye_telebot.src.navigator.buttons.telebot_buttons import BackButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import BreakButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.telebot_navigation_page import ButtonHandler
from deye_telebot.src.navigator.telebot_navigation_page import TelebotNavigationPage
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class TimeOfUseHoursPage(TelebotNavigationPage):
  def __init__(
    self,
    logger: AppLogger,
    title: str,
    tou_data_holder: TimeOfUseDataHolder,
    page_type: TimeOfUsePageType,
    next_page_type: TimeOfUsePageType,
  ) -> None:
    super().__init__(logger)
    self._title = title
    self._tou_data_holder = tou_data_holder
    self._page_type = page_type
    self._next_page_type = next_page_type
    self._time_of_use_line_index = -1
    self._time_pattern = re.compile(r"(\d+):(\d+)")

  @property
  def page_type(self) -> Enum:
    return self._page_type

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return self._title

  @property
  def need_user_input(self) -> bool:
    return True

  async def on_navigate( # type: ignore[override]
      self,
      navigator: TelebotPageNavigator,
      *,
      time_of_use_line_index: int,
  ) -> None:
    TimeOfUseHelper.check_bounds(self._tou_data_holder.tou_data.times.values, time_of_use_line_index)
    self._time_of_use_line_index = time_of_use_line_index

  def create_buttons(self) -> None:
    old_value = -1
    if self._time_of_use_line_index >= 0:
      old_value = self._tou_data_holder.tou_data.times.values[self._time_of_use_line_index].hour

    for hour in range(24):
      if hour > 0 and hour % 4 == 0:
        self.register_button(BreakButtonNode())

      style = ButtonStyle.default
      if hour == old_value:
        style = ButtonStyle.success

      btn = ButtonNode(text = f"{hour:02}", style = style)
      self.register_button(btn, self._create_hour_handler(hour))

    self.register_button(BreakButtonNode())
    self.register_button(BackButtonNode(), self._handle_back)

  async def on_user_input(self, navigator: TelebotPageNavigator, text: str) -> None:
    match = self._time_pattern.match(text)
    if match:
      hour = int(match.group(1))
      minute = int(match.group(2))

      if not (0 <= hour <= 23):
        raise ValueError("Hour value should be from 0 to 23")

      if not (0 <= minute <= 55):
        raise ValueError("Minute value should be from 0 to 55")

      if minute % 5 != 0:
        raise ValueError("Minute should be a multiple of 5")

      await self._set_hour_and_minute_and_go_next(
        navigator = navigator,
        hour = hour,
        minute = minute,
      )
    else:
      try:
        hour = int(text)
      except Exception:
        raise ValueError("Hour value should be from 0 to 23")

      if not (0 <= hour <= 23):
        raise ValueError("Hour value should be from 0 to 23")

      await self._set_hour_and_go_next(
        navigator = navigator,
        hour = hour,
      )

  async def _handle_back(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(TimeOfUsePageType.edit)

  def _create_hour_handler(self, hour: int) -> ButtonHandler:
    async def handler(navigator: TelebotPageNavigator) -> None:
      await self._set_hour_and_go_next(navigator, hour)

    return handler

  async def _set_hour_and_go_next(
    self,
    navigator: TelebotPageNavigator,
    hour: int,
  ) -> None:
    await navigator.navigate(
      self._next_page_type,
      selected_hour = hour,
      time_of_use_line_index = self._time_of_use_line_index,
    )

  async def _set_hour_and_minute_and_go_next(
    self,
    navigator: TelebotPageNavigator,
    hour: int,
    minute: int,
  ) -> None:
    TimeOfUseHelper.check_bounds(self._tou_data_holder.tou_data.times.values, self._time_of_use_line_index)
    self._tou_data_holder.tou_data.times.values[self._time_of_use_line_index].hour = hour
    self._tou_data_holder.tou_data.times.values[self._time_of_use_line_index].minute = minute
    await navigator.navigate(TimeOfUsePageType.edit)

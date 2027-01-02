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

class TimeOfUseMinutesPage(TelebotNavigationPage):
  def __init__(
    self,
    logger: AppLogger,
    title: str,
    tou_data_holder: TimeOfUseDataHolder,
    page_type: TimeOfUsePageType,
    prev_page_type: TimeOfUsePageType,
  ) -> None:
    super().__init__(logger)
    self._title = title
    self._tou_data_holder = tou_data_holder
    self._page_type = page_type
    self._prev_page_type = prev_page_type
    self._time_of_use_line_index = -1
    self._selected_hour = -1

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
    selected_hour: int,
  ) -> None:
    TimeOfUseHelper.check_bounds(self._tou_data_holder.tou_data.times.values, time_of_use_line_index)
    self._time_of_use_line_index = time_of_use_line_index
    self._selected_hour = selected_hour

  def create_buttons(self) -> None:
    old_value = -1
    if self._time_of_use_line_index >= 0:
      old_value = self._tou_data_holder.tou_data.times.values[self._time_of_use_line_index].minute

    minutes = list(range(0, 60, 5))

    for i, minute in enumerate(minutes):
      if i > 0 and i % 4 == 0:
        self.register_button(BreakButtonNode())

      style = ButtonStyle.default
      if minute == old_value:
        style = ButtonStyle.success

      btn = ButtonNode(text = f"{minute:02}", style = style)
      self.register_button(btn, self._create_minute_handler(minute))

    self.register_button(BreakButtonNode())
    self.register_button(BackButtonNode(), self._handle_back)

  async def on_user_input(self, navigator: TelebotPageNavigator, text: str) -> None:
    try:
      minute = int(text)
    except Exception:
      raise ValueError("Minute value should be from 0 to 55")

    if not (0 <= minute <= 55):
      raise ValueError("Minute value should be from 0 to 55")

    if minute % 5 != 0:
      raise ValueError("Minute should be a multiple of 5")

    await self._set_minute_and_go_back(
      navigator = navigator,
      minute = minute,
    )

  async def _handle_back(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(
      self._prev_page_type,
      time_of_use_line_index = self._time_of_use_line_index,
    )

  def _create_minute_handler(self, minute: int) -> ButtonHandler:
    async def handler(navigator: TelebotPageNavigator) -> None:
      await self._set_minute_and_go_back(navigator, minute)

    return handler

  async def _set_minute_and_go_back(
    self,
    navigator: TelebotPageNavigator,
    minute: int,
  ) -> None:
    TimeOfUseHelper.check_bounds(self._tou_data_holder.tou_data.times.values, self._time_of_use_line_index)
    self._tou_data_holder.tou_data.times.values[self._time_of_use_line_index].hour = self._selected_hour
    self._tou_data_holder.tou_data.times.values[self._time_of_use_line_index].minute = minute
    await navigator.navigate(TimeOfUsePageType.edit)

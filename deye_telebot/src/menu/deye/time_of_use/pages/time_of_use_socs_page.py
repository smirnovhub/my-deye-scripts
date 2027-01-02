import telebot

from enum import Enum
from typing import List, Union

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

class TimeOfUseSocsPage(TelebotNavigationPage):
  def __init__(
    self,
    logger: AppLogger,
    tou_data_holder: TimeOfUseDataHolder,
    minimum_soc: int,
  ) -> None:
    super().__init__(logger)
    self._tou_data_holder = tou_data_holder
    self._time_of_use_line_index = -1

    self._socs = self._generate_values(min_val = minimum_soc)

    self._min_soc = min(self._socs)
    self._max_soc = max(self._socs)

    self._min_soc = max(self._min_soc, minimum_soc)

    self._row_length = 4

  @property
  def page_type(self) -> Enum:
    return TimeOfUsePageType.socs

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return "Battery SOC, %:"

  @property
  def need_user_input(self) -> bool:
    return True

  async def on_navigate( # type: ignore[override]
      self,
      navigator: TelebotPageNavigator,
      *,
      time_of_use_line_index: int,
  ) -> None:
    TimeOfUseHelper.check_upper_bounds(self._tou_data_holder.tou_data.socs.values, time_of_use_line_index)
    self._time_of_use_line_index = time_of_use_line_index

  def create_buttons(self) -> None:
    old_value = -1
    if self._time_of_use_line_index < 0:
      first_item = self._tou_data_holder.tou_data.socs.values[0]
      if all(x == first_item for x in self._tou_data_holder.tou_data.socs.values):
        old_value = first_item
    else:
      old_value = self._tou_data_holder.tou_data.socs.values[self._time_of_use_line_index]

    for index, soc in enumerate(self._socs):
      if index > 0 and (index % self._row_length) == 0:
        self.register_button(BreakButtonNode())

      style = ButtonStyle.default
      if soc == old_value:
        style = ButtonStyle.success

      btn = ButtonNode(text = str(soc), style = style)
      self.register_button(btn, self._create_soc_handler(soc))

    self.register_button(BreakButtonNode())
    self.register_button(BackButtonNode(), self._handle_back)

  async def on_user_input(self, navigator: TelebotPageNavigator, text: str) -> None:
    try:
      soc = int(text)
    except Exception:
      raise ValueError(f"SOC value should be from {self._min_soc} to {self._max_soc}")

    if not (self._min_soc <= soc <= self._max_soc):
      raise ValueError(f"SOC value should be from {self._min_soc} to {self._max_soc}")

    await self._set_soc_and_go_back(
      navigator = navigator,
      soc = soc,
    )

  async def _handle_back(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(TimeOfUsePageType.edit)

  def _create_soc_handler(self, soc: int) -> ButtonHandler:
    async def handler(navigator: TelebotPageNavigator) -> None:
      await self._set_soc_and_go_back(navigator, soc)

    return handler

  async def _set_soc_and_go_back(
    self,
    navigator: TelebotPageNavigator,
    soc: int,
  ) -> None:
    if not (self._min_soc <= soc <= self._max_soc):
      raise ValueError(f"SOC value should be from {self._min_soc} to {self._max_soc}")

    if self._time_of_use_line_index < 0:
      # Replace all elements in the list with the new value
      self._tou_data_holder.tou_data.socs.values[:] = [soc] * len(self._tou_data_holder.tou_data.socs.values)
    else:
      self._tou_data_holder.tou_data.socs.values[self._time_of_use_line_index] = soc

    await navigator.navigate(TimeOfUsePageType.edit)

  def _generate_values(
    self,
    min_val: int,
    step: int = 5,
    target_count: int = 20,
    transition_point: int = 90,
    max_val: int = 100,
  ) -> List[int]:
    # Start with min_val
    result: List[int] = [min_val]

    # Fill Zone A: multiples of step strictly below transition_point
    first_multiple = min_val if min_val % step == 0 else min_val + (step - min_val % step)
    current = first_multiple
    while current < transition_point:
      if current > min_val:
        result.append(current)
      current += step

    # FORCE transition_point into the sequence
    if result[-1] != transition_point:
      result.append(transition_point)

    # Calculate how many slots are left to reach target_count
    # max_val will be the last one, so we need (target_count - current_len) more
    current_len = len(result)
    needed_count = target_count - current_len

    if needed_count <= 0:
      # If we already have enough, trim and ensure max_val
      final = result[:target_count - 1]
      final.append(max_val)
      return final

    # Zone B: Uniformly distribute remaining integers between transition_point and max_val
    last_val = result[-1] # This is now exactly 90
    total_gap = max_val - last_val

    for i in range(1, needed_count + 1):
      # Linear interpolation to find the next integer
      # (i / needed_count) ensures we land exactly on max_val at the last step
      next_val = last_val + (total_gap * i) // needed_count

      # Ensure uniqueness
      if next_val > result[-1]:
        result.append(int(next_val))
      else:
        result.append(result[-1] + 1)

    # Final safeguard for length
    if len(result) > target_count:
      result = result[:target_count - 1] + [max_val]

    return result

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

class TimeOfUsePowersPage(TelebotNavigationPage):
  def __init__(
    self,
    logger: AppLogger,
    tou_data_holder: TimeOfUseDataHolder,
  ) -> None:
    super().__init__(logger)
    self._tou_data_holder = tou_data_holder
    self._time_of_use_line_index = -1
    self._powers = [
      [0, 250, 500],
      [750, 1000, 1250],
      [1500, 2000, 2500],
      [3000, 3500, 4000],
      [4500, 5000, 6000],
    ]
    self._min_val = min(x for row in self._powers for x in row)
    self._max_val = max(x for row in self._powers for x in row)

  @property
  def page_type(self) -> Enum:
    return TimeOfUsePageType.powers

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return "Battery power, W:"

  @property
  def need_user_input(self) -> bool:
    return True

  async def on_navigate( # type: ignore[override]
      self,
      navigator: TelebotPageNavigator,
      *,
      time_of_use_line_index: int,
  ) -> None:
    TimeOfUseHelper.check_upper_bounds(self._tou_data_holder.tou_data.powers.values, time_of_use_line_index)
    self._time_of_use_line_index = time_of_use_line_index

  def create_buttons(self) -> None:
    old_value = -1
    if self._time_of_use_line_index < 0:
      first_item = self._tou_data_holder.tou_data.powers.values[0]
      if all(x == first_item for x in self._tou_data_holder.tou_data.powers.values):
        old_value = first_item
    else:
      old_value = self._tou_data_holder.tou_data.powers.values[self._time_of_use_line_index]

    for row_index, row in enumerate(self._powers):
      if row_index > 0:
        self.register_button(BreakButtonNode())

      for power in row:
        style = ButtonStyle.default
        if power == old_value:
          style = ButtonStyle.success

        btn = ButtonNode(text = str(power), style = style)
        self.register_button(btn, self._create_power_handler(power))

    if self._time_of_use_line_index < 0:
      values = self._tou_data_holder.tou_data.powers.values
      all_zero = len(values) > 0 and all(x == 0 for x in values)
      all_max = len(values) > 0 and all(x == self._max_val for x in values)

      # Hide bulk scaling buttons when all values are already zero
      if not all_zero:
        self.register_button(BreakButtonNode())
        if not all_max:
          self.register_button(ButtonNode(text = "Double All"), self._handle_double_all)
        self.register_button(ButtonNode(text = "Half All"), self._handle_half_all)

    self.register_button(BreakButtonNode())
    self.register_button(BackButtonNode(), self._handle_back)

  async def on_user_input(self, navigator: TelebotPageNavigator, text: str) -> None:
    try:
      power = int(text)
    except Exception:
      raise ValueError(f"Power value should be from {self._min_val} to {self._max_val}")

    if not (self._min_val <= power <= self._max_val):
      raise ValueError(f"Power value should be from {self._min_val} to {self._max_val}")

    await self._set_power_and_go_back(
      navigator = navigator,
      power = power,
    )

  async def _handle_back(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(TimeOfUsePageType.edit)

  async def _handle_double_all(self, navigator: TelebotPageNavigator) -> None:
    # Multiply all power values by 2 and keep previously highlighted indices
    values = self._tou_data_holder.tou_data.powers.values
    clipped_indices = {i for i, x in enumerate(values) if x * 2 > self._max_val}
    values[:] = [min(x * 2, self._max_val) for x in values]
    self._tou_data_holder.clipped_power_indices.update(clipped_indices)

    if clipped_indices:
      await navigator.send_message_with_remove_with_delay(f"Some power values clipped by {self._max_val} W")

    await navigator.navigate(TimeOfUsePageType.edit)

  async def _handle_half_all(self, navigator: TelebotPageNavigator) -> None:
    # Integer-divide all power values by 2 and keep previously highlighted indices
    values = self._tou_data_holder.tou_data.powers.values
    old_values = list(values)
    values[:] = [x // 2 for x in values]
    zeroed_indices = {i for i, (old, new) in enumerate(zip(old_values, values)) if old != 0 and new == 0}
    self._tou_data_holder.clipped_power_indices.update(zeroed_indices)

    if zeroed_indices:
      await navigator.send_message_with_remove_with_delay("Some power values became zero")

    await navigator.navigate(TimeOfUsePageType.edit)

  def _create_power_handler(self, power: int) -> ButtonHandler:
    async def handler(navigator: TelebotPageNavigator) -> None:
      await self._set_power_and_go_back(navigator, power)

    return handler

  async def _set_power_and_go_back(
    self,
    navigator: TelebotPageNavigator,
    power: int,
  ) -> None:
    if self._time_of_use_line_index < 0:
      # Replace all elements in the list with the new value
      self._tou_data_holder.tou_data.powers.values[:] = [power] * len(self._tou_data_holder.tou_data.powers.values)
      self._tou_data_holder.clipped_power_indices.clear()
    else:
      self._tou_data_holder.tou_data.powers.values[self._time_of_use_line_index] = power
      self._tou_data_holder.clipped_power_indices.discard(self._time_of_use_line_index)

    await navigator.navigate(TimeOfUsePageType.edit)

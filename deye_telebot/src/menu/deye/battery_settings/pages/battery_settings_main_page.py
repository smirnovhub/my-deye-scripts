import copy
import telebot

from enum import Enum
from typing import Union

from common.utils.app_logger import AppLogger
from deye_telebot.src.menu.deye.battery_settings.battery_settings_data import BatterySettingsData
from deye_telebot.src.menu.deye.battery_settings.battery_settings_helper import BatterySettingsHelper
from deye_telebot.src.menu.deye.battery_settings.pages.battery_settings_page_type import BatterySettingsPageType
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import CancelButtonNode
from deye_telebot.src.navigator.telebot_navigation_page import TelebotNavigationPage
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class BatterySettingsMainPage(TelebotNavigationPage):
  def __init__(
    self,
    logger: AppLogger,
    batt_data: BatterySettingsData,
    title: str,
  ) -> None:
    super().__init__(logger)
    self._batt_data_original_values = copy.deepcopy(batt_data.values)
    self._title = title

  @property
  def page_type(self) -> Enum:
    return BatterySettingsPageType.main

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return BatterySettingsHelper.get_data_as_rich_message(
      title = self._title,
      values = self._batt_data_original_values,
    )

  def create_buttons(self) -> None:
    self.register_button(ButtonNode("Edit"), self._handle_edit)
    self.register_button(CancelButtonNode(), self._handle_cancel)

  def get_goodbye_message(self) -> Union[str, telebot.types.InputRichMessage]:
    return BatterySettingsHelper.get_data_as_rich_message(
      title = f"{self._title} cancel",
      values = self._batt_data_original_values,
    )

  async def _handle_edit(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(BatterySettingsPageType.edit)

  async def _handle_cancel(self, navigator: TelebotPageNavigator) -> None:
    await navigator.stop(
      BatterySettingsHelper.get_data_as_rich_message(
        title = f"{self._title} cancel",
        values = self._batt_data_original_values,
      ))

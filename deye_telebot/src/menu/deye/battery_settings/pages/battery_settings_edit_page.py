import copy
import telebot

from enum import Enum
from typing import Union

from common.utils.app_logger import AppLogger
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye_telebot.src.menu.deye.battery_settings.battery_settings_data import BatterySettingsData
from deye_telebot.src.menu.deye.battery_settings.battery_settings_helper import BatterySettingsHelper
from deye_telebot.src.menu.deye.battery_settings.battery_settings_registers import BatterySettingsRegisters
from deye_telebot.src.menu.deye.battery_settings.pages.battery_settings_page_type import BatterySettingsPageType
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.navigator.buttons.button_style import ButtonStyle
from deye_telebot.src.navigator.buttons.telebot_buttons import BreakButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import CancelButtonNode
from deye_telebot.src.navigator.telebot_navigation_page import ButtonHandler
from deye_telebot.src.navigator.telebot_navigation_page import TelebotNavigationPage
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class BatterySettingsEditPage(TelebotNavigationPage):
  def __init__(
    self,
    logger: AppLogger,
    batt_data: BatterySettingsData,
    deye_loggers: DeyeLoggers,
    title: str,
  ) -> None:
    super().__init__(logger)
    self._deye_loggers = deye_loggers
    self._batt_data = batt_data
    self._batt_data_original_values = copy.deepcopy(batt_data.values)
    self._title = title

  @property
  def page_type(self) -> Enum:
    return BatterySettingsPageType.edit

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return self._title

  @property
  def need_user_input(self) -> bool:
    return True

  def create_buttons(self) -> None:
    value = 0
    style = ButtonStyle.default

    for page, val in self._batt_data.values.items():
      if val < value:
        style = ButtonStyle.danger

      self._make_buttons(
        page_type = page,
        title = page.name,
        style = style,
      )
      value = val

    if self._need_save():
      self.register_button(ButtonNode("Save"), self._handle_save)

    self.register_button(CancelButtonNode(), self._handle_cancel)

  def get_goodbye_message(self) -> Union[str, telebot.types.InputRichMessage]:
    return BatterySettingsHelper.get_data_as_rich_message(
      title = f"{self._title} cancel",
      values = self._batt_data_original_values,
    )

  def _make_buttons(
    self,
    page_type: BatterySettingsPageType,
    title: str,
    style: ButtonStyle,
  ) -> None:
    button = ButtonNode(
      text = f"{self._batt_data.values[page_type]}%",
      style = style,
      key = f"{page_type}",
    )
    self.register_button(ButtonNode(text = title, style = style), self._create_navigation_handler(page_type))
    self.register_button(button, self._create_navigation_handler(page_type))
    self.register_button(BreakButtonNode())

  async def _handle_cancel(self, navigator: TelebotPageNavigator) -> None:
    await navigator.stop(
      BatterySettingsHelper.get_data_as_rich_message(
        title = f"{self._title} cancel",
        values = self._batt_data_original_values,
      ))

  async def on_user_input(self, navigator: TelebotPageNavigator, text: str) -> None:
    await navigator.stop(
      BatterySettingsHelper.get_data_as_rich_message(
        title = self._title,
        values = self._batt_data_original_values,
      ))

  def _create_navigation_handler(self, target_page: Enum) -> ButtonHandler:
    async def handler(navigator: TelebotPageNavigator) -> None:
      await navigator.navigate(target_page)

    return handler

  def _need_save(self) -> bool:
    return self._batt_data.values != self._batt_data_original_values

  async def _handle_save(self, navigator: TelebotPageNavigator) -> None:
    holder = DeyeRegistersHolderAsync(
      loggers = [self._deye_loggers.master],
      register_creator = lambda prefix: BatterySettingsRegisters(prefix),
      **TelebotDeyeHelper.holder_kwargs,
    )

    try:
      await holder.read_registers()

      registers = holder.master_registers

      for page, register_name in self._batt_data.register_names.items():
        reg = registers.get_register_by_name(register_name)
        if reg is None:
          raise ValueError(f"{register_name} not found")

        expected_value = self._batt_data.old_values[page]
        if reg.value != expected_value:
          raise ValueError(f"{reg.description} was changed unexpectedly since last read")

      for page, value in self._batt_data.values.items():
        register_name = self._batt_data.register_names[page]
        reg = registers.get_register_by_name(register_name)

        if reg is None:
          raise ValueError(f"{register_name} not found")

        if reg.value != value:
          await holder.write_register(
            reg,
            value,
            validate_after_write = True,
          )

      message = BatterySettingsHelper.get_data_as_rich_message(
        title = f"{self._title} saved",
        values = self._batt_data.values,
      )

      await navigator.stop(message)
    finally:
      holder.disconnect()

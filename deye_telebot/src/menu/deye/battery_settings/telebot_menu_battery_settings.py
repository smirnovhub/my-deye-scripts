import telebot

from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye_telebot.src.di.context.navigator_context import NavigatorContext
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.battery_settings.battery_settings_data import BatterySettingsData
from deye_telebot.src.menu.deye.battery_settings.battery_settings_registers import BatterySettingsRegisters
from deye_telebot.src.menu.deye.battery_settings.pages.battery_settings_edit_page import BatterySettingsEditPage
from deye_telebot.src.menu.deye.battery_settings.pages.battery_settings_main_page import BatterySettingsMainPage
from deye_telebot.src.menu.deye.battery_settings.pages.battery_settings_page_type import BatterySettingsPageType
from deye_telebot.src.menu.deye.battery_settings.pages.battery_settings_socs_page import BatterySettingsSocsPage
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class TelebotMenuBatterySettings(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
    navigator_context: NavigatorContext,
  ) -> None:
    super().__init__(context)
    self._deye_loggers = context.deye_loggers
    self._navigator_context = navigator_context

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.deye_battery_settings

  async def process_message(self, message: telebot.types.Message) -> None:
    # Should be local to avoid issues with locks and threads
    holder = DeyeRegistersHolderAsync(
      loggers = [self._deye_loggers.master],
      register_creator = lambda prefix: BatterySettingsRegisters(prefix),
      **TelebotDeyeHelper.holder_kwargs,
    )

    try:
      await holder.read_registers()
    finally:
      holder.disconnect()

    registers = holder.master_registers

    navigator = TelebotPageNavigator(context = self._navigator_context)

    batt_data = BatterySettingsData(
      values = {
        BatterySettingsPageType.shutdown_soc: registers.battery_shutdown_soc_register.value,
        BatterySettingsPageType.low_batt_soc: registers.battery_low_batt_soc_register.value,
        BatterySettingsPageType.restart_soc: registers.battery_restart_soc_register.value,
      },
      old_values = {
        BatterySettingsPageType.shutdown_soc: registers.battery_shutdown_soc_register.value,
        BatterySettingsPageType.low_batt_soc: registers.battery_low_batt_soc_register.value,
        BatterySettingsPageType.restart_soc: registers.battery_restart_soc_register.value,
      },
      register_names = {
        BatterySettingsPageType.shutdown_soc: registers.battery_shutdown_soc_register.name,
        BatterySettingsPageType.low_batt_soc: registers.battery_low_batt_soc_register.name,
        BatterySettingsPageType.restart_soc: registers.battery_restart_soc_register.name,
      },
    )

    title = "Battery settings:"

    main_page = BatterySettingsMainPage(
      logger = self.logger,
      batt_data = batt_data,
      title = title,
    )

    edit_page = BatterySettingsEditPage(
      logger = self.logger,
      batt_data = batt_data,
      deye_loggers = self._deye_loggers,
      title = title,
    )

    navigator.register_page(main_page)
    navigator.register_page(edit_page)

    for page_type in batt_data.values:
      navigator.register_page(
        BatterySettingsSocsPage(
          logger = self.logger,
          page_type = page_type,
          batt_data = batt_data,
        ))

    await navigator.start(
      page = main_page,
      chat_id = message.chat.id,
    )

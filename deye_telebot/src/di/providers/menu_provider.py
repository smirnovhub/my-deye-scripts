from typing import List, Type

from dishka import Provider, Scope, provide_all

from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.handlers.telebot_base_handler import TelebotBaseHandler
from deye_telebot.src.handlers.telebot_logging_handler import TelebotLoggingHandler
from deye_telebot.src.handlers.telebot_logging_middleware import TelebotLoggingMiddleware
from deye_telebot.src.handlers.telebot_run_command_from_button_handler import TelebotRunCommandFromButtonHandler
from deye_telebot.src.menu.deye.all.telebot_menu_all_info import TelebotMenuAllInfo
from deye_telebot.src.menu.deye.all.telebot_menu_all_today_stat import TelebotMenuAllTodayStat
from deye_telebot.src.menu.deye.all.telebot_menu_all_total_stat import TelebotMenuAllTotalStat
from deye_telebot.src.menu.deye.battery_settings.telebot_menu_battery_settings import TelebotMenuBatterySettings
from deye_telebot.src.menu.deye.forecast.telebot_menu_battery_forecast import TelebotMenuBatteryForecast
from deye_telebot.src.menu.deye.forecast.telebot_menu_battery_forecast_by_percent import TelebotMenuBatteryForecastByPercent
from deye_telebot.src.menu.deye.forecast.telebot_menu_battery_forecast_by_time import TelebotMenuBatteryForecastByTime
from deye_telebot.src.menu.deye.graphs.telebot_menu_graphs import TelebotMenuGraphs
from deye_telebot.src.menu.deye.master.settings.telebot_menu_all_settings import TelebotMenuAllSettings
from deye_telebot.src.menu.deye.master.settings.telebot_menu_master_settings import TelebotMenuMasterSettings
from deye_telebot.src.menu.deye.master.telebot_menu_master_info import TelebotMenuMasterInfo
from deye_telebot.src.menu.deye.master.telebot_menu_master_today_stat import TelebotMenuMasterTodayStat
from deye_telebot.src.menu.deye.master.telebot_menu_master_total_stat import TelebotMenuMasterTotalStat
from deye_telebot.src.menu.deye.slave.telebot_menu_slave_info import TelebotMenuSlaveInfo
from deye_telebot.src.menu.deye.slave.telebot_menu_slave_today_stat import TelebotMenuSlaveTodayStat
from deye_telebot.src.menu.deye.slave.telebot_menu_slave_total_stat import TelebotMenuSlaveTotalStat
from deye_telebot.src.menu.deye.telebot_menu_cache import TelebotMenuCache
from deye_telebot.src.menu.deye.telebot_menu_sync_time import TelebotMenuSyncTime
from deye_telebot.src.menu.deye.telebot_menu_writable_registers import TelebotMenuWritableRegisters
from deye_telebot.src.menu.deye.time_of_use.telebot_menu_time_of_use import TelebotMenuTimeOfUse
from deye_telebot.src.menu.other.docker.telebot_menu_docker import TelebotMenuDocker
from deye_telebot.src.menu.other.telebot_menu_restart import TelebotMenuRestart
from deye_telebot.src.menu.other.telebot_menu_revert import TelebotMenuRevert
from deye_telebot.src.menu.other.telebot_menu_test import TelebotMenuTest
from deye_telebot.src.menu.other.telebot_menu_unknown_command_handler import TelebotMenuUnknownCommandHandler
from deye_telebot.src.menu.other.telebot_menu_update import TelebotMenuUpdate
from deye_telebot.src.menu.telebot_menu_item_handler import TelebotMenuItemHandler

COMMON_HANDLERS: List[Type[TelebotBaseHandler]] = [
  TelebotLoggingHandler,
  TelebotRunCommandFromButtonHandler,
]

DEFAULT_MENU_ITEMS: List[Type[TelebotMenuItemHandler]] = []

AUTHORIZED_MENU_ITEMS: List[Type[TelebotMenuItemHandler]] = [
  TelebotMenuAllInfo,
  TelebotMenuMasterInfo,
  TelebotMenuSlaveInfo,
  TelebotMenuAllTodayStat,
  TelebotMenuAllTotalStat,
  TelebotMenuMasterTodayStat,
  TelebotMenuMasterTotalStat,
  TelebotMenuSlaveTodayStat,
  TelebotMenuSlaveTotalStat,
  TelebotMenuAllSettings,
  TelebotMenuMasterSettings,
  TelebotMenuGraphs,
  TelebotMenuTimeOfUse,
  TelebotMenuBatterySettings,
  TelebotMenuBatteryForecast,
  TelebotMenuBatteryForecastByPercent,
  TelebotMenuBatteryForecastByTime,
  TelebotMenuSyncTime,
  TelebotMenuRestart,
  TelebotMenuRevert,
  TelebotMenuCache,
  TelebotMenuUpdate,
  TelebotMenuTest,
  TelebotMenuDocker,
]

WRITABLE_REGISTERS_MENU_ITEMS: List[Type[TelebotMenuItemHandler]] = [
  TelebotMenuWritableRegisters,
]

class MenuProvider(Provider):
  scope = Scope.APP

  handlers = provide_all(
    *COMMON_HANDLERS,
    *DEFAULT_MENU_ITEMS,
    *AUTHORIZED_MENU_ITEMS,
    *WRITABLE_REGISTERS_MENU_ITEMS,
    TelebotLoggingMiddleware,
    TelebotMenuUnknownCommandHandler,
    TelebotMenuContext,
  )

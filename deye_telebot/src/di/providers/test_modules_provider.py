from typing import List, Type

from dishka import Provider, Scope, provide, provide_all

from deye.src.loggers.deye_loggers import DeyeLoggers
from deye_telebot.src.di.context.test_module_context import TestModuleContext
from deye_telebot.src.di.providers.telebot_test_modules import TelebotTestModules
from deye_telebot.src.menu.deye.registers.accumulated_info_registers import AccumulatedInfoRegisters
from deye_telebot.src.menu.deye.registers.all_settings_registers import AllSettingsRegisters
from deye_telebot.src.menu.deye.registers.forecast_registers import ForecastRegisters
from deye_telebot.src.menu.deye.registers.master_info_registers import MasterInfoRegisters
from deye_telebot.src.menu.deye.registers.master_settings_registers import MasterSettingsRegisters
from deye_telebot.src.menu.deye.registers.slave_info_registers import SlaveInfoRegisters
from deye_telebot.src.menu.deye.registers.today_stat_registers import TodayStatRegisters
from deye_telebot.src.menu.deye.registers.total_stat_registers import TotalStatRegisters
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.test.telebot_allowed_commands_test_module import TelebotAllowedCommandsTestModule
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule
from deye_telebot.src.test.telebot_blocked_user_test_module import TelebotBlockedUserTestModule
from deye_telebot.src.test.telebot_inverter_time_sync_test_module import TelebotInverterTimeSyncTestModule
from deye_telebot.src.test.telebot_registers_test_module import TelebotRegistersTestModule
from deye_telebot.src.test.telebot_unauthorized_user_test_module import TelebotUnauthorizedUserTestModule
from deye_telebot.src.test.telebot_unknown_command_test_module import TelebotUnknownCommandTestModule
from deye_telebot.src.test.telebot_writable_registers_buttons_test_module import TelebotWritableRegistersButtonsTestModule
from deye_telebot.src.test.telebot_writable_registers_test1_module import TelebotWritableRegistersTest1Module
from deye_telebot.src.test.telebot_writable_registers_test2_module import TelebotWritableRegistersTest2Module
from deye_telebot.src.test.telebot_writable_registers_test3_module import TelebotWritableRegistersTest3Module
from deye_telebot.src.test.telebot_writable_registers_test4_module import TelebotWritableRegistersTest4Module
from deye_telebot.src.test.telebot_writable_registers_test5_module import TelebotWritableRegistersTest5Module
from deye_telebot.src.test.telebot_writable_registers_undo_test_module import TelebotWritableRegistersUndoTestModule
from deye_telebot.src.test.teletest import TeleTest
from deye_telebot.src.users.telebot_test_users import TelebotTestUsers

TEST_MODULES: List[Type[TelebotBaseTestModule]] = [
  TelebotBlockedUserTestModule,
  TelebotUnauthorizedUserTestModule,
  TelebotUnknownCommandTestModule,
  TelebotAllowedCommandsTestModule,
  TelebotWritableRegistersTest1Module,
  TelebotWritableRegistersTest2Module,
  TelebotWritableRegistersTest3Module,
  TelebotWritableRegistersTest4Module,
  TelebotWritableRegistersTest5Module,
  TelebotWritableRegistersUndoTestModule,
  TelebotWritableRegistersButtonsTestModule,
  TelebotInverterTimeSyncTestModule,
]

class TestModulesProvider(Provider):
  scope = Scope.APP

  modules = provide_all(
    *TEST_MODULES,
    TeleTest,
    TestModuleContext,
  )

  @provide
  def test_users(self) -> TelebotTestUsers:
    return TelebotTestUsers()

  @provide
  def register_test_modules(
    self,
    context: TestModuleContext,
    deye_loggers: DeyeLoggers,
  ) -> TelebotTestModules:
    modules: List[TelebotBaseTestModule] = [
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_all_info,
        register_creator = lambda prefix: AccumulatedInfoRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.master.name,
        command = TelebotMenuItem.deye_master_info,
        register_creator = lambda prefix: MasterInfoRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_all_today_stat,
        register_creator = lambda prefix: TodayStatRegisters(prefix),
        title = TelebotConstants.today_stat_title,
      ),
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.master.name,
        command = TelebotMenuItem.deye_master_today_stat,
        register_creator = lambda prefix: TodayStatRegisters(prefix),
        title = TelebotConstants.today_stat_title,
      ),
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_all_total_stat,
        register_creator = lambda prefix: TotalStatRegisters(prefix),
        title = TelebotConstants.total_stat_title,
      ),
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.master.name,
        command = TelebotMenuItem.deye_master_total_stat,
        register_creator = lambda prefix: TotalStatRegisters(prefix),
        title = TelebotConstants.total_stat_title,
      ),
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_all_settings,
        register_creator = lambda prefix: AllSettingsRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.master.name,
        command = TelebotMenuItem.deye_master_settings,
        register_creator = lambda prefix: MasterSettingsRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_battery_forecast,
        register_creator = lambda prefix: ForecastRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_battery_forecast_by_percent,
        register_creator = lambda prefix: ForecastRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        context = context,
        name = deye_loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_battery_forecast_by_time,
        register_creator = lambda prefix: ForecastRegisters(prefix),
      ),
    ]

    for logger in deye_loggers.slaves:
      modules.extend([
        TelebotRegistersTestModule(
          context = context,
          name = logger.name,
          command = TelebotMenuItem.deye_slave_info,
          register_creator = lambda prefix: SlaveInfoRegisters(prefix),
        ),
        TelebotRegistersTestModule(
          context = context,
          name = logger.name,
          command = TelebotMenuItem.deye_slave_today_stat,
          register_creator = lambda prefix: TodayStatRegisters(prefix),
          title = TelebotConstants.today_stat_title,
        ),
        TelebotRegistersTestModule(
          context = context,
          name = logger.name,
          command = TelebotMenuItem.deye_slave_total_stat,
          register_creator = lambda prefix: TotalStatRegisters(prefix),
          title = TelebotConstants.total_stat_title,
        ),
      ])

    return TelebotTestModules(
      modules = modules,
      modules_types = TEST_MODULES,
    )

import asyncio
import shutil

from pathlib import Path
from typing import List, Optional

from common.utils.common_utils import CommonUtils
from common.utils.debug_timer import DebugTimerWithLog
from common.utils.telegram_send_message_async import TelegramAsync
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye_telebot.src.di.app_logger import AppLogger
from deye_telebot.src.handlers.telebot_logging_middleware import TelebotLoggingMiddleware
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
from deye_telebot.src.telebot_utils import TelebotUtils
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
from deye_telebot.src.test.testable_telebot import TestableTelebot

class TeleTest:
  def __init__(
    self,
    bot: TestableTelebot,
    logger: AppLogger,
  ) -> None:
    self._bot = bot
    self._log = logger
    self._loggers = DeyeLoggers()

  async def run_tests(self) -> None:
    if not self._loggers.is_test_loggers:
      raise ValueError("Your loggers are not test loggers")

    self._clear_old_logs()

    servers: List[SolarmanTestServer] = []

    for logger in self._loggers.loggers:
      servers.append(
        SolarmanTestServer(
          name = logger.name,
          address = logger.address,
          serial = logger.serial,
          port = logger.port,
        ))

    await DeyeTestHelper.wait_for_solarman_servers_ready(self._loggers.loggers)

    modules = self._get_test_modules(self._bot)
    module: Optional[TelebotBaseTestModule] = None

    try:
      for module in modules:
        self._clear_data(servers)
        self._log.info(f"Running module {type(module).__name__}...")
        with DebugTimerWithLog(type(module).__name__):
          await module.run_tests(servers)
        self._log.info(f"Module {type(module).__name__} done successfully")
      self._log.info(DeyeTestHelper.test_success_str)
    except Exception as e:
      info = ""
      if isinstance(module, TelebotRegistersTestModule):
        info = (f"(name = {module._name}, command = {module._command}, "
                f"register_creator = {type(module._register_creator(module._name)).__name__})")
      msg = f"An exception occurred while running {type(module).__name__}{info}: {TelebotUtils.escape_html(str(e))}"
      self._log.error(msg)
      await asyncio.sleep(1)
      await TelegramAsync.send_private_telegram_message(
        f"{CommonUtils.large_red_circle_emoji} "
        f"<b>Telebot test failed</b> while running "
        f"{type(module).__name__}{info}: {TelebotUtils.escape_html(str(e))}")

  def _clear_old_logs(self) -> None:
    data_dir = Path(TelebotUtils.get_data_dir())
    log_dirs = [
      data_dir / TelebotLoggingMiddleware.KNOWN_USERS_MESSAGES_PATH,
      data_dir / TelebotLoggingMiddleware.UNKNOWN_USERS_MESSAGES_PATH,
    ]

    for log_dir in log_dirs:
      if not log_dir.is_dir():
        continue

      # Remove only directory contents so log folders remain in place
      self._log.info(f"Clearing contents of {log_dir}...")
      for entry in log_dir.iterdir():
        try:
          if entry.is_symlink() or entry.is_file():
            entry.unlink()
          elif entry.is_dir():
            shutil.rmtree(entry)
        except FileNotFoundError:
          continue

  def _clear_data(self, servers: List[SolarmanTestServer]) -> None:
    self._bot.clear_messages()
    for server in servers:
      server.clear_registers()
      server.clear_registers_status()

  def _get_test_modules(self, bot: TestableTelebot) -> List[TelebotBaseTestModule]:
    modules: List[TelebotBaseTestModule] = [
      TelebotBlockedUserTestModule(bot),
      TelebotUnauthorizedUserTestModule(bot),
      TelebotUnknownCommandTestModule(bot),
      TelebotAllowedCommandsTestModule(bot),
      TelebotWritableRegistersTest1Module(bot),
      TelebotWritableRegistersTest2Module(bot),
      TelebotWritableRegistersTest3Module(bot),
      TelebotWritableRegistersTest4Module(bot),
      TelebotWritableRegistersTest5Module(bot),
      TelebotWritableRegistersUndoTestModule(bot),
      TelebotWritableRegistersButtonsTestModule(bot),
      TelebotInverterTimeSyncTestModule(bot),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_all_info,
        register_creator = lambda prefix: AccumulatedInfoRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.master.name,
        command = TelebotMenuItem.deye_master_info,
        register_creator = lambda prefix: MasterInfoRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_all_today_stat,
        register_creator = lambda prefix: TodayStatRegisters(prefix),
        title = TelebotConstants.today_stat_title,
      ),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.master.name,
        command = TelebotMenuItem.deye_master_today_stat,
        register_creator = lambda prefix: TodayStatRegisters(prefix),
        title = TelebotConstants.today_stat_title,
      ),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_all_total_stat,
        register_creator = lambda prefix: TotalStatRegisters(prefix),
        title = TelebotConstants.total_stat_title,
      ),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.master.name,
        command = TelebotMenuItem.deye_master_total_stat,
        register_creator = lambda prefix: TotalStatRegisters(prefix),
        title = TelebotConstants.total_stat_title,
      ),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_all_settings,
        register_creator = lambda prefix: AllSettingsRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.master.name,
        command = TelebotMenuItem.deye_master_settings,
        register_creator = lambda prefix: MasterSettingsRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_battery_forecast,
        register_creator = lambda prefix: ForecastRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_battery_forecast_by_percent,
        register_creator = lambda prefix: ForecastRegisters(prefix),
      ),
      TelebotRegistersTestModule(
        bot,
        name = self._loggers.accumulated_registers_prefix,
        command = TelebotMenuItem.deye_battery_forecast_by_time,
        register_creator = lambda prefix: ForecastRegisters(prefix),
      ),
    ]

    for logger in self._loggers.slaves:
      modules.extend([
        TelebotRegistersTestModule(
          bot,
          name = logger.name,
          command = TelebotMenuItem.deye_slave_info,
          register_creator = lambda prefix: SlaveInfoRegisters(prefix),
        ),
        TelebotRegistersTestModule(
          bot,
          name = logger.name,
          command = TelebotMenuItem.deye_slave_today_stat,
          register_creator = lambda prefix: TodayStatRegisters(prefix),
          title = TelebotConstants.today_stat_title,
        ),
        TelebotRegistersTestModule(
          bot,
          name = logger.name,
          command = TelebotMenuItem.deye_slave_total_stat,
          register_creator = lambda prefix: TotalStatRegisters(prefix),
          title = TelebotConstants.total_stat_title,
        ),
      ])

    return modules

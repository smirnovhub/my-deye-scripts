import asyncio
import shutil

from pathlib import Path
from typing import List, Optional

from dishka import AsyncContainer

from common.utils.common_utils import CommonUtils
from common.utils.debug_timer import DebugTimerWithLog
from common.utils.telegram_send_message_async import TelegramAsync
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye_telebot.src.di.app_logger import AppLogger
from deye_telebot.src.di.providers.telebot_test_modules import TelebotTestModules
from deye_telebot.src.handlers.telebot_logging_middleware import TelebotLoggingMiddleware
from deye_telebot.src.telebot_utils import TelebotUtils
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule
from deye_telebot.src.test.telebot_registers_test_module import TelebotRegistersTestModule
from deye_telebot.src.test.testable_telebot import TestableTelebot

class TeleTest:
  def __init__(
    self,
    bot: TestableTelebot,
    container: AsyncContainer,
    logger: AppLogger,
    deye_loggers: DeyeLoggers,
    register_test_modules: TelebotTestModules,
  ) -> None:
    self._bot = bot
    self._container = container
    self._log = logger
    self._deye_loggers = deye_loggers
    self._register_test_modules = register_test_modules

  async def run_tests(self) -> None:
    if not self._deye_loggers.is_test_loggers:
      raise ValueError("Your loggers are not test loggers")

    self._clear_old_logs()

    servers: List[SolarmanTestServer] = []

    for logger in self._deye_loggers.loggers:
      servers.append(
        SolarmanTestServer(
          name = logger.name,
          address = logger.address,
          serial = logger.serial,
          port = logger.port,
        ))

    await DeyeTestHelper.wait_for_solarman_servers_ready(self._deye_loggers.loggers)

    modules = await self._get_test_modules()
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

  async def _get_test_modules(self) -> List[TelebotBaseTestModule]:
    modules = [await self._container.get(test_type) for test_type in self._register_test_modules.modules_types]
    modules.extend(self._register_test_modules.modules)
    return modules

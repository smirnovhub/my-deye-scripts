import asyncio
import logging
import telebot

from telebot.async_telebot import AsyncTeleBot

from typing import List

from common.utils.env_utils import EnvUtils
from common.utils.telegram_send_message_async import TelegramAsync
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.utils.deye_utils import DeyeUtils
from deye_telebot.src.git.telebot_local_update_checker_async import TelebotLocalUpdateCheckerAsync
from deye_telebot.src.handlers.telebot_base_handler import TelebotBaseHandler
from deye_telebot.src.handlers.telebot_logging_handler import TelebotLoggingHandler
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
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler import TelebotMenuItemHandler
from deye_telebot.src.telebot_async_step_manager import TelebotAsyncStepManager
from deye_telebot.src.telebot_auth_helper import TelebotAuthHelper
from deye_telebot.src.telebot_utils import TelebotUtils
from deye_telebot.src.test.teletest import TeleTest
from deye_telebot.src.test.testable_telebot import TestableTelebot
from deye_telebot.src.users.telebot_user import TelebotUser
from deye_telebot.src.users.telebot_users import TelebotUsers

class MyTelebot:
  def __init__(
    self,
    bot: AsyncTeleBot,
    logger: logging.Logger,
  ) -> None:
    self._bot = bot
    self._users = TelebotUsers()
    self._loggers = DeyeLoggers()
    self._auth_helper = TelebotAuthHelper()
    self._update_checker = TelebotLocalUpdateCheckerAsync()
    self._logger = logger
    self._admin_user_id = EnvUtils.get_telegram_admin_user_id()

  async def initialize(self) -> None:
    TelebotAsyncStepManager.setup(self._bot)

    # Launch the monitoring task in the background loop
    asyncio.create_task(TelebotUtils.monitor_hanging_tasks(300))

    data_dir = TelebotUtils.get_data_dir()
    DeyeUtils.ensure_dir_exists(data_dir)

    await self._print_commands(telebot.types.BotCommandScopeDefault())
    await self._print_commands(telebot.types.BotCommandScopeAllPrivateChats())
    await self._print_commands(telebot.types.BotCommandScopeAllGroupChats())
    await self._print_commands(telebot.types.BotCommandScopeAllChatAdministrators())

    try:
      # Save the current commit hash when the bot starts
      # This ensures that future checks can detect local repository changes
      await self._update_checker.update_last_commit_hash()
    except Exception as e:
      self._logger.exception("Error while updating last commit hash")
      await TelegramAsync.send_private_telegram_message(f"Error while updating last commit hash: {e}")

    # Register common handlers
    for handler in self.get_common_handlers(self._bot):
      handler.register_handlers()

    default_menu_items = self.get_default_menu_items(self._bot)
    authorized_menu_items = self.get_authorized_menu_items(self._bot)
    authorized_menu_items.extend(self.get_writable_registers_menu_items(self._bot))

    # unknown command handler should be always last
    authorized_menu_items.append(TelebotMenuUnknownCommandHandler(self._bot))

    default_commands: List[telebot.types.BotCommand] = []

    for menu_item in default_menu_items:
      if menu_item.command.is_acceptable(self._loggers.system_type):
        default_commands.extend(menu_item.get_commands())
      menu_item.register_handlers()

    for menu_item in authorized_menu_items:
      menu_item.register_handlers()

    await self._bot.set_my_commands(default_commands, scope = telebot.types.BotCommandScopeDefault())
    await self._bot.set_my_commands(default_commands, scope = telebot.types.BotCommandScopeAllPrivateChats())
    await self._bot.set_my_commands(default_commands, scope = telebot.types.BotCommandScopeAllGroupChats())
    await self._bot.set_my_commands(default_commands, scope = telebot.types.BotCommandScopeAllChatAdministrators())
    await self._bot.set_chat_menu_button(menu_button = telebot.types.MenuButtonCommands())

    # Add all commands for admin user
    admin_commands: List[telebot.types.BotCommand] = []
    for menu_item in authorized_menu_items:
      if menu_item.command.is_acceptable(self._loggers.system_type):
        cmds = menu_item.get_commands()
        admin_commands.extend(cmds)

    try:
      await self._bot.set_my_commands(
        admin_commands,
        scope = telebot.types.BotCommandScopeChat(chat_id = self._admin_user_id),
      )
    except Exception:
      self._logger.exception(f"An exception occurred while setting commands for user {self._admin_user_id}")

    for user in self._users.allowed_users:
      if user.id == self._admin_user_id:
        # We already set commands for admin user
        continue

      if self._users.is_user_blocked(user.id):
        continue

      authorized_commands: List[telebot.types.BotCommand] = []
      for menu_item in authorized_menu_items:
        if menu_item.is_item_allowed_for_user(user) and menu_item.command.is_acceptable(self._loggers.system_type):
          commands = menu_item.get_commands()
          for command in commands:
            if menu_item.command != TelebotMenuItem.deye_writable_registers:
              authorized_commands.append(command)
            elif self._auth_helper.is_writable_register_allowed(user.id, command.command):
              authorized_commands.append(command)

      # For test purposes only!
      # if not authorized_commands:
      # authorized_commands = default_commands

      try:
        await self._bot.set_my_commands(
          authorized_commands,
          scope = telebot.types.BotCommandScopeChat(chat_id = user.id),
        )
      except Exception:
        self._logger.exception(f"An exception occurred while setting commands for user {user.id}")

    for user in self._users.blocked_users:
      if user.id == self._admin_user_id:
        # We can't block admin user
        continue

      try:
        await self._bot.set_my_commands([], scope = telebot.types.BotCommandScopeChat(chat_id = user.id))
      except Exception:
        self._logger.exception(f"An exception occurred while setting command for blocked user {user.id}")

    try:
      await self._send_user_list()
    except Exception:
      self._logger.exception("An exception occurred while sending user list")

  def get_common_handlers(self, bot: AsyncTeleBot) -> List[TelebotBaseHandler]:
    return [
      TelebotLoggingHandler(bot),
      TelebotRunCommandFromButtonHandler(bot),
    ]

  def get_default_menu_items(self, bot: AsyncTeleBot) -> List[TelebotMenuItemHandler]:
    return []

  def get_authorized_menu_items(
    self,
    bot: AsyncTeleBot,
  ) -> List[TelebotMenuItemHandler]:
    return [
      TelebotMenuAllInfo(bot),
      TelebotMenuMasterInfo(bot),
      TelebotMenuSlaveInfo(bot),
      TelebotMenuAllTodayStat(bot),
      TelebotMenuAllTotalStat(bot),
      TelebotMenuMasterTodayStat(bot),
      TelebotMenuMasterTotalStat(bot),
      TelebotMenuSlaveTodayStat(bot),
      TelebotMenuSlaveTotalStat(bot),
      TelebotMenuAllSettings(bot),
      TelebotMenuMasterSettings(bot),
      TelebotMenuGraphs(bot),
      TelebotMenuTimeOfUse(bot),
      TelebotMenuBatterySettings(bot),
      TelebotMenuBatteryForecast(bot),
      TelebotMenuBatteryForecastByPercent(bot),
      TelebotMenuBatteryForecastByTime(bot),
      TelebotMenuSyncTime(bot),
      TelebotMenuRestart(bot),
      TelebotMenuRevert(bot),
      TelebotMenuCache(bot),
      TelebotMenuUpdate(bot),
      TelebotMenuTest(bot),
      TelebotMenuDocker(bot),
    ]

  def get_writable_registers_menu_items(
    self,
    bot: AsyncTeleBot,
  ) -> List[TelebotMenuItemHandler]:
    return [
      TelebotMenuWritableRegisters(bot),
    ]

  async def run_tests(self) -> None:
    if not isinstance(self._bot, TestableTelebot):
      raise TypeError(f"Can't run tests because telebot is not {TestableTelebot.__name__}")

    teletest = TeleTest(
      bot = self._bot,
      logger = self._logger,
    )

    await teletest.run_tests()

  async def _print_commands(self, scope: telebot.types.BotCommandScope) -> None:
    commands = await self._bot.get_my_commands(scope = scope, language_code = None)
    self._logger.info(f"{scope.type} commands:")
    for cmd in commands:
      self._logger.info(f"  /{cmd.command} - {cmd.description}")

  def _format_user_section(
    self,
    title: str,
    users: List[TelebotUser],
  ) -> str:
    if not users:
      return f"<b>{title}:</b>\n    no users\n"

    lines: List[str] = []

    for user in users:
      entry = f"    {user.id} ({user.name})"
      lines.append(entry)

    return f"<b>{title}:</b>\n" + "\n".join(lines) + "\n"

  async def _send_user_list(self) -> None:
    admins = [user for user in self._users.allowed_users if user.id == self._admin_user_id]

    sections = [
      self._format_user_section("Admin users", admins),
      self._format_user_section("Allowed users", self._users.allowed_users),
      self._format_user_section("Blocked users", self._users.blocked_users),
    ]

    chat_id = EnvUtils.get_telegram_private_chat_id()
    await self._bot.send_message(
      chat_id = chat_id,
      text = "".join(sections),
      parse_mode = "HTML",
    )

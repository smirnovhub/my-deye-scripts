import asyncio
import telebot

from typing import List
from dishka import AsyncContainer
from telebot.async_telebot import AsyncTeleBot

from common.utils.env_utils import EnvUtils
from common.utils.telegram_send_message_async import TelegramAsync
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.utils.deye_utils import DeyeUtils
from deye_telebot.src.di.app_logger import AppLogger
from deye_telebot.src.di.providers.menu_provider import AUTHORIZED_MENU_ITEMS
from deye_telebot.src.di.providers.menu_provider import COMMON_HANDLERS
from deye_telebot.src.di.providers.menu_provider import DEFAULT_MENU_ITEMS
from deye_telebot.src.di.providers.menu_provider import WRITABLE_REGISTERS_MENU_ITEMS
from deye_telebot.src.git.telebot_local_update_checker_async import TelebotLocalUpdateCheckerAsync
from deye_telebot.src.menu.other.telebot_menu_unknown_command_handler import TelebotMenuUnknownCommandHandler
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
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
    container: AsyncContainer,
    logger: AppLogger,
    users: TelebotUsers,
    auth_helper: TelebotAuthHelper,
    unknown_command_handler: TelebotMenuUnknownCommandHandler,
    update_checker: TelebotLocalUpdateCheckerAsync,
    deye_loggers: DeyeLoggers,
  ) -> None:
    self._bot = bot
    self._logger = logger
    self._users = users
    self._auth_helper = auth_helper
    self._container = container
    self._unknown_command_handler = unknown_command_handler
    self._update_checker = update_checker
    self._deye_loggers = deye_loggers

  async def initialize(self) -> None:
    self._logger.info(f"{self.__class__.__name__}: initializing...")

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
    for handler_type in COMMON_HANDLERS:
      handler = await self._container.get(handler_type)
      handler.register_handlers()

    authorized_menu_items = [
      await self._container.get(item_type) for item_type in (AUTHORIZED_MENU_ITEMS + WRITABLE_REGISTERS_MENU_ITEMS)
    ]

    # unknown command handler should be always last
    authorized_menu_items.append(self._unknown_command_handler)

    default_commands: List[telebot.types.BotCommand] = []

    for menu_item_type in DEFAULT_MENU_ITEMS:
      menu_item = await self._container.get(menu_item_type)
      if menu_item.command.is_acceptable(self._deye_loggers.system_type):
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
      if menu_item.command.is_acceptable(self._deye_loggers.system_type):
        cmds = menu_item.get_commands()
        admin_commands.extend(cmds)

    try:
      await self._bot.set_my_commands(
        admin_commands,
        scope = telebot.types.BotCommandScopeChat(chat_id = self._users.admin_user_id),
      )
    except Exception:
      self._logger.exception(f"An exception occurred while setting commands for user {self._users.admin_user_id}")

    for user in self._users.allowed_users:
      if self._users.is_user_admin(user.id):
        # We already set commands for admin user
        continue

      if self._users.is_user_blocked(user.id):
        continue

      authorized_commands: List[telebot.types.BotCommand] = []
      for menu_item in authorized_menu_items:
        if menu_item.is_item_allowed_for_user(user) and menu_item.command.is_acceptable(self._deye_loggers.system_type):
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
      if self._users.is_user_admin(user.id):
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
    admins = [user for user in self._users.allowed_users if self._users.is_user_admin(user.id)]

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

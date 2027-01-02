import asyncio
import telebot

from abc import ABC, abstractmethod
from typing import List, Optional, Set, NoReturn

from common.exceptions.deye_exceptions import DeyeKnownException
from common.utils.async_retry import async_retry
from deye.src.registers.deye_register import DeyeRegister
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye_telebot.src.di.context.test_module_context import TestModuleContext
from deye_telebot.src.test.telebot_fake_test_message import TelebotFakeTestMessage
from deye_telebot.src.users.telebot_user import TelebotUser

class TelebotBaseTestModule(ABC):
  def __init__(
    self,
    context: TestModuleContext,
  ) -> None:
    self._bot = context.bot
    self._logger = context.logger
    self._deye_loggers = context.deye_loggers

  @property
  @abstractmethod
  def description(self) -> str:
    pass

  @abstractmethod
  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    pass

  def get_master_server(self, servers: List[SolarmanTestServer]) -> SolarmanTestServer:
    master_server: Optional[SolarmanTestServer] = None

    for srv in servers:
      if srv.name == self._deye_loggers.master.name:
        master_server = srv
        break

    if master_server is None:
      raise DeyeKnownException("Master server not found")

    return master_server

  def get_all_registered_commands(self) -> List[str]:
    """
    Retrieve all command names registered via @bot.message_handler decorators.

    This method scans the bot's internal message handlers and collects all command
    names declared in their 'filters'. It does not include commands registered
    through the Telegram Bot API (via set_my_commands).

    Returns:
        list[str]: A sorted list of unique command names.
    """
    commands: Set[str] = set()

    for handler in self._bot.message_handlers:
      filters = handler.get("filters", {})
      if isinstance(filters, dict):
        cmds = filters.get("commands")
        if cmds:
          commands.update(cmds)

    return sorted(commands)

  async def send_text(self, user: TelebotUser, text: str) -> None:
    message = TelebotFakeTestMessage.make(
      text = text,
      user_id = user.id,
      first_name = user.name,
    )

    # Run message processing in the background without blocking
    asyncio.create_task(self._bot.process_new_messages([message]))

  async def send_button_click(self, user: TelebotUser, data: str) -> None:
    message = TelebotFakeTestMessage.make(
      text = data,
      user_id = user.id,
      first_name = user.name,
    )

    if not message.from_user:
      return

    query = telebot.types.CallbackQuery(
      id = "321",
      chat_instance = "fake",
      json_string = "",
      from_user = message.from_user,
      data = data,
      message = message,
    )

    # Run message processing in the background without blocking
    asyncio.create_task(self._bot.process_new_callback_query([query]))

  @async_retry(retries = 15, delay = 0.001, multiplier = 2.0, log_exception = False)
  async def wait_for_text(self, text: str) -> None:
    self._logger.info(f"Waiting for message '{text}'...")

    if not self._bot.is_messages_contains(text):
      raise DeyeKnownException(f"Waiting for message '{text}'...")

    self._logger.info(f"Received message '{text}'")
    self._bot.clear_messages()

  @async_retry(retries = 15, delay = 0.001, multiplier = 2.0, log_exception = False)
  async def wait_for_text_regex(self, text: str) -> None:
    self._logger.info(f"Waiting for message '{text}'...")

    if not self._bot.is_messages_contains_regex(text):
      raise DeyeKnownException(f"Waiting for message '{text}'...")

    self._logger.info(f"Received message '{text}'")
    self._bot.clear_messages()

  @async_retry(retries = 15, delay = 0.001, multiplier = 2.0, log_exception = False)
  async def wait_for_text_regex_and_get_undo_data(self, text: str) -> str:
    self._logger.info(f"Waiting for message with undo '{text}'...")

    data = self._bot.get_undo_data_regex(text)
    if data is None:
      raise DeyeKnownException(f"Waiting for message with undo '{text}'...")

    self._logger.info(f"Received message with undo '{text}'")
    self._bot.clear_messages()

    return str(data)

  @async_retry(retries = 15, delay = 0.001, multiplier = 2.0, log_exception = False)
  async def wait_for_text_regex_and_get_buttons_data(self, text: str) -> List[str]:
    self._logger.info(f"Waiting for message with buttons '{text}'...")

    data = self._bot.get_buttons_data_regex(text)
    if data is None:
      raise DeyeKnownException(f"Waiting for message with buttons '{text}'...")

    self._logger.info(f"Received message with buttons '{text}'")
    self._bot.clear_messages()

    return data

  @async_retry(retries = 15, delay = 0.001, multiplier = 2.0, log_exception = False)
  async def wait_for_server_changes(self, server: SolarmanTestServer, register: DeyeRegister) -> None:
    self._logger.info(f"Waiting for register '{register.name}' change on server side...")

    if not server.is_registers_written(register.address, register.quantity):
      raise DeyeKnownException(f"Waiting for register '{register.name}' change on server side...")

    self._logger.info(f"Register '{register.name}' changed on server side")

  def error(self, message: str) -> NoReturn:
    self._logger.error(message)
    raise DeyeKnownException(message)

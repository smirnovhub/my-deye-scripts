import asyncio
import logging
import telebot

from typing import Any, Callable, List, Optional, Set, NoReturn

from common.exceptions.deye_exceptions import DeyeKnownException
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.registers.deye_register import DeyeRegister
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye_telebot.src.test.telebot_fake_test_message import TelebotFakeTestMessage
from deye_telebot.src.test.testable_telebot import TestableTelebot
from deye_telebot.src.users.telebot_user import TelebotUser

class TelebotBaseTestModule:
  def __init__(
    self,
    bot: TestableTelebot,
  ) -> None:
    self._bot = bot
    self._log = logging.getLogger()
    self._loggers = DeyeLoggers()
    self._retry_delay_sec = 0.01
    self._retry_timeout = DeyeTestHelper.get_test_retry_timeout()

  @property
  def description(self) -> str:
    raise NotImplementedError(f"{self.__class__.__name__}: description() is not implemented")

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    raise NotImplementedError(f"{self.__class__.__name__}: run_tests() is not implemented")

  def get_master_server(self, servers: List[SolarmanTestServer]) -> SolarmanTestServer:
    master_server: Optional[SolarmanTestServer] = None

    for srv in servers:
      if srv.name == self._loggers.master.name:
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

  async def wait_for_text(self, text: str) -> None:
    def check_message() -> None:
      if not self._bot.is_messages_contains(text):
        raise DeyeKnownException(f"Waiting for message '{text}'...")

    self._log.info(f"Waiting for message '{text}'...")
    await self.call_with_retry(check_message)
    self._log.info(f"Received message '{text}'")
    self._bot.clear_messages()

  async def wait_for_text_regex(self, text: str) -> None:
    def check_message() -> None:
      if not self._bot.is_messages_contains_regex(text):
        raise DeyeKnownException(f"Waiting for message '{text}'...")

    self._log.info(f"Waiting for message '{text}'...")
    await self.call_with_retry(check_message)
    self._log.info(f"Received message '{text}'")
    self._bot.clear_messages()

  async def wait_for_text_regex_and_get_undo_data(self, text: str) -> str:
    def check_message() -> str:
      data = self._bot.get_undo_data_regex(text)
      if data is None:
        raise DeyeKnownException(f"Waiting for message with undo '{text}'...")
      return str(data)

    self._log.info(f"Waiting for message with undo '{text}'...")
    result = await self.call_with_retry(check_message)
    self._log.info(f"Received message with undo '{text}'")
    self._bot.clear_messages()

    return str(result)

  async def wait_for_text_regex_and_get_buttons_data(self, text: str) -> List[str]:
    def check_message() -> List[str]:
      data = self._bot.get_buttons_data_regex(text)
      if data is None:
        raise DeyeKnownException(f"Waiting for message with buttons '{text}'...")
      return data

    self._log.info(f"Waiting for message with buttons '{text}'...")
    result = await self.call_with_retry(check_message)
    self._log.info(f"Received message with buttons '{text}'")
    self._bot.clear_messages()

    return result

  async def wait_for_server_changes(self, server: SolarmanTestServer, register: DeyeRegister) -> None:
    def check_server() -> None:
      if not server.is_registers_written(register.address, register.quantity):
        raise DeyeKnownException(f"Waiting for register '{register.name}' change on server side...")

    self._log.info(f"Waiting for register '{register.name}' change on server side...")
    await self.call_with_retry(check_server)
    self._log.info(f"Register '{register.name}' changed on server side")

  async def call_with_retry(
    self,
    func: Callable,
    *args: Any,
    retry_delay_sec: Optional[float] = None,
    retry_timeout: Optional[int] = None,
    **kwargs: Any,
  ) -> Any:
    """
    Calls a function repeatedly until it succeeds or retries are exhausted.

    :param func: The function to call.
    :param args: Positional arguments to pass to func.
    :param kwargs: Keyword arguments to pass to func.
    :raises Exception: Re-raises the last exception if all retries fail.
    """
    if retry_delay_sec is None:
      retry_delay_sec = self._retry_delay_sec

    if retry_timeout is None:
      retry_timeout = self._retry_timeout

    last_exception: Optional[Exception] = None

    owner = getattr(func, "__self__", None)
    class_name = f"{owner.__class__.__name__}." if owner else ""
    func_name = func.__name__
    retry_attempt = 1
    total_retry_time = 0.0
    last_print_time = 0.0

    while total_retry_time < retry_timeout:
      try:
        return func(*args, **kwargs)
      except Exception as e:
        await asyncio.sleep(retry_delay_sec)
        last_exception = e
        if total_retry_time - last_print_time > 1:
          last_print_time = total_retry_time
          self._log.error(f"Call to '{class_name}{func_name}' failed: '{e}'. "
                          f"Retrying attempt {retry_attempt}...")
        retry_attempt += 1
        total_retry_time += retry_delay_sec
        if retry_delay_sec < 0.5:
          retry_delay_sec *= 2

    self._log.error(f"Retry timeout of {retry_timeout}s exceeded for {class_name}{func_name}")
    if last_exception is not None:
      raise last_exception

  def error(self, message: str) -> NoReturn:
    self._log.error(message)
    raise DeyeKnownException(message)

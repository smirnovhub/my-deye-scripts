from typing import Callable, List

from common.exceptions.deye_exceptions import DeyeKnownException
from common.utils.async_retry import async_retry
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye_telebot.src.di.context.test_module_context import TestModuleContext
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule

class TelebotRegistersTestModule(TelebotBaseTestModule):
  def __init__(
    self,
    context: TestModuleContext,
    name: str,
    command: TelebotMenuItem,
    register_creator: Callable[[str], DeyeRegisters],
    title: str = TelebotConstants.default_title,
  ) -> None:
    super().__init__(context)
    self._test_users = context.test_users
    self._name = name
    self._command = command
    self._register_creator = register_creator
    self._title = title

  @property
  def description(self) -> str:
    return f"{self._command.command.format(self._name).replace('_', ' ')} test"

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    if not self._deye_loggers.is_test_loggers:
      self.error("Your loggers are not test loggers")

    user = self._test_users.test_user1

    self._logger.info(f"Running module {type(self).__name__}: "
                      f"name = '{self._name}', "
                      f"command = '{self._command}', "
                      f"register_creator = '{type(self._register_creator(self._name)).__name__}'")

    command = f"/{self._command.command.format(self._name)}"

    self._logger.info(f"Run regular command: {command}")

    holder = await self._init_registers(servers)
    await self.send_text(user, command)
    await self._check_results(holder)

    self._logger.info(f"Run command from button: {command}")

    self._bot.clear_messages()

    holder = await self._init_registers(servers)
    await self.send_button_click(user, command)
    await self._check_results(holder)

  async def _init_registers(self, servers: List[SolarmanTestServer]) -> DeyeRegistersHolderAsync:
    for server in servers:
      server.clear_registers()
      server.clear_registers_status()

    registers = self._register_creator(self._name)

    for register in registers.all_registers:
      random_value = DeyeTestHelper.get_random_by_register_type(register)
      if random_value is None:
        continue

      for server in servers:
        random_value = DeyeTestHelper.get_random_by_register_type(register)
        if random_value is None:
          self.error(f"Unable to get random value for register '{register.name}' with type {type(register).__name__}")
          break
        server.set_register_values(random_value.register.addresses, random_value.values)

    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      loggers = self._deye_loggers.loggers,
      register_creator = self._register_creator,
      **TelebotDeyeHelper.holder_kwargs,
    )

    try:
      await holder.read_registers()
    finally:
      holder.disconnect()

    return holder

  @async_retry(retries = 15, delay = 0.001, multiplier = 2.0, log_exception = False)
  async def _check_results(self, holder: DeyeRegistersHolderAsync) -> None:
    pattern = f"{self._title}: {self._name}|{self._name} settings:"
    if not self._bot.is_messages_contains_regex(pattern):
      raise DeyeKnownException(f"Messages don't contain expected title '{pattern}'")

    found = True
    for register in holder.all_registers[self._name].all_registers:
      desc = register.description.replace("Inverter ", "")
      desc = desc.replace("Today ", "")
      desc = desc.replace("Total ", "")
      suffix = f" {register.suffix}".rstrip()
      info = f"{desc}: {register.pretty_value}{suffix}"

      if self._bot.is_messages_contains(info):
        self._logger.info(f"{info} - OK")
      else:
        self._logger.error(f"{info} - FAILED")
        found = False

    if not found:
      self.error("Some registers or values not found")
    else:
      self._logger.info("All registers and values found")

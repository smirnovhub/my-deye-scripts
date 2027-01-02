import random

from typing import List

from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye_telebot.src.di.context.test_module_context import TestModuleContext
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule

class TelebotAllowedCommandsTestModule(TelebotBaseTestModule):
  """
  Module `TelebotAllowedCommandsTestModule` verifies that the Telegram bot
  enforces **command access rights** correctly for a specific allowed user.

  The goal is to ensure that the user can only execute permitted commands
  and register modifications, while all other commands are blocked.

  **Test flow:**
  - Defines allowed commands and registers for the user.
  - Identifies writable registers that are not allowed for modification.
  - Sends all registered commands without arguments:
    - Allowed registers → bot prompts for current value input.
    - Allowed commands → bot responds with relevant info.
    - Disabled registers → bot informs the user they cannot change it.
    - Any other command → bot responds that it is not allowed.
  - Sends commands with arguments for disallowed registers and commands:
    - Confirms that the bot rejects unauthorized changes.

  This module ensures that command permissions and access controls are
  enforced correctly for the user.
  """
  def __init__(
    self,
    context: TestModuleContext,
  ) -> None:
    super().__init__(context)
    self._test_users = context.test_users

  @property
  def description(self) -> str:
    return "allowed commands test"

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    if not self._deye_loggers.is_test_loggers:
      self.error("Your loggers are not test loggers")

    user = self._test_users.test_user3
    registers = DeyeRegisters()

    allowed_commands: List[str] = [
      TelebotMenuItem.deye_all_info.command.format(self._deye_loggers.accumulated_registers_prefix),
      TelebotMenuItem.deye_master_total_stat.command.format(self._deye_loggers.master.name),
    ]

    for logger in self._deye_loggers.slaves:
      allowed_commands.append(TelebotMenuItem.deye_slave_today_stat.command.format(logger.name))

    allowed_registers: List[str] = [
      registers.time_of_use_power_register.name,
      registers.grid_peak_shaving_power_register.name,
      registers.zero_export_power_register.name,
    ]

    disabled_registers: List[str] = []

    for register in registers.all_registers:
      if register.can_write:
        if register.name not in allowed_registers:
          disabled_registers.append(register.name)

    self._logger.info("Checking commands without arguments...")

    for command in self.get_all_registered_commands():
      cmd = f"/{command}"
      self._logger.info(f"Sending command '{cmd}' from user {user.id} {user.name}")
      await self.send_text(user, cmd)

      titles = [
        TelebotConstants.default_title,
        TelebotConstants.today_stat_title,
        TelebotConstants.total_stat_title,
      ]

      if command in disabled_registers:
        reg = registers.get_register_by_name(command)
        if reg:
          await self.wait_for_text_regex(f"You can't change.+{reg.description}")
      elif command in allowed_registers:
        reg = registers.get_register_by_name(command)
        if reg:
          await self.wait_for_text_regex(f"Current.+{reg.description}.+value:.*Enter new value")
      elif command in allowed_commands:
        await self.wait_for_text_regex(":|".join(titles))
      else:
        await self.wait_for_text("Command is not allowed")

    self._logger.info("Checking commands with arguments...")

    for command in self.get_all_registered_commands():
      if command in allowed_registers or command in allowed_commands:
        continue

      cmd = f"/{command} {random.randint(1000, 9999)}"
      self._logger.info(f"Sending command '{cmd}' from user {user.id} {user.name}")
      await self.send_text(user, cmd)

      if command in disabled_registers:
        reg = registers.get_register_by_name(command)
        if reg:
          await self.wait_for_text_regex(f"You can't change.+{reg.description}")
      else:
        await self.wait_for_text("Command is not allowed")

    self._logger.info("Seems commands access rights processed correctly")

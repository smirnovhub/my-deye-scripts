from typing import List

from datetime import datetime

from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye.src.utils.deye_utils import DeyeUtils
from deye_telebot.src.di.context.test_module_context import TestModuleContext
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule

class TelebotInverterTimeSyncTestModule(TelebotBaseTestModule):
  """
  Module `TelebotInverterTimeSyncTestModule` tests the **inverter time
  synchronization** feature via the Telegram bot.

  The goal is to ensure that the bot correctly synchronizes the inverter's
  system time with the server time, handling large time differences with
  user confirmation when needed.

  **Test flow:**
  - Selects the inverter system time register and sets a random time on the server.
  - Sends the time sync command via the bot (regular command and button click).
  - If the time difference exceeds a threshold, confirms the synchronization prompt.
  - Verifies that the inverter's time is updated correctly on the server.
  - Checks that the bot reports the change from the old to the new time.

  This module ensures reliable time synchronization, proper handling of large
  time differences, and correct reporting by the bot.
  """
  def __init__(
    self,
    context: TestModuleContext,
  ) -> None:
    super().__init__(context)
    self._test_users = context.test_users
    self._registers = DeyeRegisters()

  @property
  def description(self) -> str:
    return "inverter time sync test"

  async def run_tests(self, servers: List[SolarmanTestServer]) -> None:
    user = self._test_users.test_user1

    if not self._deye_loggers.is_test_loggers:
      self.error("Your loggers are not test loggers")

    master_server = self.get_master_server(servers)

    register = self._registers.inverter_system_time_register

    rnd = DeyeTestHelper.get_random_by_register_type(register)
    if rnd is None:
      self.error(f"Unable to get random value for register '{register.name}' with type {type(register).__name__}")
      return

    self._logger.info(f"Setting time to server: {rnd.value}")
    master_server.set_register_values(register.addresses, rnd.values)

    date_time = datetime.strptime(rnd.value, DeyeUtils.time_format_str)
    time_diff = date_time - DeyeUtils.get_current_time()
    diff_seconds = abs(time_diff.total_seconds())

    command = f"/{TelebotMenuItem.deye_sync_time.command}"

    self._logger.info(f"Run regular command: {command}")

    await self.send_text(user, command)

    if diff_seconds > TelebotConstants.inverter_system_time_too_big_difference.total_seconds():
      await self.wait_for_text_regex(f"The difference is about {diff_seconds} seconds"
                                     ".+Are you sure to sync inverter time")

      self._logger.info("Replying 'yes' for time sync confirmation...")
      await self.send_text(user, "yes")

    changed_to = DeyeUtils.get_current_time().strftime(DeyeUtils.time_format_str)
    changed_pattern = (rf"{register.description}.+changed "
                       f"from {rnd.value} "
                       f"to {changed_to}")

    await self.wait_for_text_regex(changed_pattern)
    await self.wait_for_server_changes(master_server, register)

    self._logger.info(f"Run command from button: {command}")

    self._bot.clear_messages()

    master_server.clear_registers()
    master_server.clear_registers_status()

    rnd = DeyeTestHelper.get_random_by_register_type(register)
    if rnd is None:
      self.error(f"Unable to get random value for register '{register.name}' with type {type(register).__name__}")
      return

    self._logger.info(f"Setting time to server: {rnd.value}")
    master_server.set_register_values(register.addresses, rnd.values)

    date_time = datetime.strptime(rnd.value, DeyeUtils.time_format_str)
    time_diff = date_time - DeyeUtils.get_current_time()
    diff_seconds = abs(time_diff.total_seconds())

    await self.send_button_click(user, command)

    if diff_seconds > TelebotConstants.inverter_system_time_too_big_difference.total_seconds():
      await self.wait_for_text_regex(f"The difference is about {diff_seconds} seconds"
                                     ".+Are you sure to sync inverter time")

      self._logger.info("Replying 'yes' for time sync confirmation...")
      await self.send_text(user, "yes")

    changed_pattern = (rf"{register.description}.+changed "
                       f"from {rnd.value} "
                       f"to {changed_to}")

    await self.wait_for_text_regex(changed_pattern)
    await self.wait_for_server_changes(master_server, register)

    self._logger.info("Seems inverter time sync works correctly")

from enum import Enum

from deye.src.registers.read_write.time_of_use.data.time_of_use_times import TimeOfUseTimes
from deye_telebot.src.menu.deye.time_of_use.buttons.time_of_use_switch_button_node import TimeOfUseSwitchButtonNode
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_page_type import TimeOfUsePageType
from deye_telebot.src.menu.deye.time_of_use.time_of_use_data_holder import TimeOfUseDataHolder
from deye_telebot.src.navigator.buttons.button_style import ButtonStyle
from deye_telebot.src.navigator.buttons.telebot_buttons import BreakButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.telebot_navigation_page import ButtonHandler
from deye_telebot.src.navigator.telebot_navigation_page import TelebotNavigationPage
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class TimeOfUseScheduleButtons:
  def __init__(
    self,
    tou_data_holder: TimeOfUseDataHolder,
  ) -> None:
    super().__init__()
    self._tou_data_holder = tou_data_holder
    self._tou_data = tou_data_holder.tou_data
    self._is_data_correct = True

  def create_buttons(self, page: TelebotNavigationPage) -> None:
    page.register_button(ButtonNode("Grid"), self._toggle_all_grid)
    page.register_button(ButtonNode("Gen"), self._toggle_all_gen)
    page.register_button(ButtonNode("Start"), self._handle_nothing)
    page.register_button(ButtonNode("End"), self._handle_nothing)
    page.register_button(ButtonNode("Pwr"), self._create_navigation_handler(TimeOfUsePageType.powers))
    page.register_button(ButtonNode("Batt"), self._create_navigation_handler(TimeOfUsePageType.socs))
    page.register_button(BreakButtonNode())

    charges = self._tou_data.charges.values
    times = self._tou_data.times.values
    powers = self._tou_data.powers.values
    socs = self._tou_data.socs.values

    count = len(times)

    for i in range(count):
      charge = charges[i]
      time = times[i]
      next_time = times[(i + 1) % count]

      interval_style = ButtonStyle.default
      if not TimeOfUseTimes.is_interval_correct(start = time, end = next_time):
        self._is_data_correct = False
        interval_style = ButtonStyle.danger

      power_style = ButtonStyle.danger if i in self._tou_data_holder.clipped_power_indices else ButtonStyle.default

      grid = TimeOfUseSwitchButtonNode(enabled = charge.grid_charge, key = f"grid{i}")
      gen = TimeOfUseSwitchButtonNode(enabled = charge.gen_charge, key = f"gen{i}")
      start = ButtonNode(text = f"{time.hour:02d}:{time.minute:02d}", style = interval_style, key = f"start{i}")
      end = ButtonNode(text = f"{next_time.hour:02d}:{next_time.minute:02d}", style = interval_style, key = f"end{i}")
      power = ButtonNode(text = str(powers[i]), style = power_style, key = f"power{i}")
      soc = ButtonNode(text = f"{socs[i]}%", key = f"soc{i}")

      page.register_button(grid, self._create_toggle_grid_handler(i))
      page.register_button(gen, self._create_toggle_gen_handler(i))
      page.register_button(start, self._create_navigation_handler(TimeOfUsePageType.start_hours, i))
      page.register_button(end, self._create_navigation_handler(TimeOfUsePageType.end_hours, (i + 1) % count))
      page.register_button(power, self._create_navigation_handler(TimeOfUsePageType.powers, i))
      page.register_button(soc, self._create_navigation_handler(TimeOfUsePageType.socs, i))
      page.register_button(BreakButtonNode())

  @property
  def is_data_correct(self) -> bool:
    return self._is_data_correct

  def _create_toggle_grid_handler(self, line_index: int) -> ButtonHandler:
    # The handler now accepts both navigator and button_node
    async def handler(navigator: TelebotPageNavigator) -> None:
      value = self._tou_data.charges.values[line_index].grid_charge
      self._tou_data.charges.values[line_index].grid_charge = not value
      await navigator.update()

    return handler

  async def _toggle_all_grid(self, navigator: TelebotPageNavigator) -> None:
    # Determine target state: if any is disabled, enable all. Otherwise, disable all.
    charges = self._tou_data.charges.values
    target_state = any(not c.grid_charge for c in charges)

    for charge in charges:
      charge.grid_charge = target_state

    await navigator.update()

  def _create_toggle_gen_handler(self, line_index: int) -> ButtonHandler:
    # The handler now accepts both navigator and button_node
    async def handler(navigator: TelebotPageNavigator) -> None:
      value = self._tou_data.charges.values[line_index].gen_charge
      self._tou_data.charges.values[line_index].gen_charge = not value
      await navigator.update()

    return handler

  async def _toggle_all_gen(self, navigator: TelebotPageNavigator) -> None:
    # Determine target state: if any is disabled, enable all. Otherwise, disable all.
    charges = self._tou_data.charges.values
    target_state = any(not c.gen_charge for c in charges)

    for charge in charges:
      charge.gen_charge = target_state

    await navigator.update()

  def _create_navigation_handler(self, target_page: Enum, line_index: int = -1) -> ButtonHandler:
    async def handler(navigator: TelebotPageNavigator) -> None:
      await navigator.navigate(target_page, time_of_use_line_index = line_index)

    return handler

  async def _handle_nothing(self, navigator: TelebotPageNavigator) -> None:
    await navigator.send_message_with_remove_with_delay(
      text = "This button does nothing",
      delay = 1,
    )

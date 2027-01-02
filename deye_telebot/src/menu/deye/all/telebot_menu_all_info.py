from deye_telebot.src.di.menu.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.all.telebot_menu_all_base import TelebotMenuAllBase
from deye_telebot.src.menu.deye.registers.accumulated_info_registers import AccumulatedInfoRegisters
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem

class TelebotMenuAllInfo(TelebotMenuAllBase):
  def __init__(
    self,
    context: TelebotMenuContext,
  ) -> None:
    super().__init__(
      context = context,
      registers_class = AccumulatedInfoRegisters,
      all_command = TelebotMenuItem.deye_all_info,
      master_command = TelebotMenuItem.deye_master_info,
      slave_command = TelebotMenuItem.deye_slave_info,
    )

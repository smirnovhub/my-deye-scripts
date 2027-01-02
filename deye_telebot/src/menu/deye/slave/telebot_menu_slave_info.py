from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.registers.slave_info_registers import SlaveInfoRegisters
from deye_telebot.src.menu.deye.slave.telebot_menu_slave_base import TelebotMenuSlaveTotalBase
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem

class TelebotMenuSlaveInfo(TelebotMenuSlaveTotalBase):
  def __init__(
    self,
    context: TelebotMenuContext,
  ) -> None:
    super().__init__(
      context = context,
      registers_class = SlaveInfoRegisters,
      all_command = TelebotMenuItem.deye_all_info,
      master_command = TelebotMenuItem.deye_master_info,
      slave_command = TelebotMenuItem.deye_slave_info,
    )

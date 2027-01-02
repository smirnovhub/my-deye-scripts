from deye_telebot.src.di.menu.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.all.telebot_menu_all_base import TelebotMenuAllBase
from deye_telebot.src.menu.deye.all.telebot_menu_all_base import TelebotMenuAllBase
from deye_telebot.src.menu.deye.registers.total_stat_registers import TotalStatRegisters
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.telebot_constants import TelebotConstants

class TelebotMenuAllTotalStat(TelebotMenuAllBase):
  def __init__(
    self,
    context: TelebotMenuContext,
  ) -> None:
    super().__init__(
      context = context,
      registers_class = TotalStatRegisters,
      all_command = TelebotMenuItem.deye_all_total_stat,
      master_command = TelebotMenuItem.deye_master_total_stat,
      slave_command = TelebotMenuItem.deye_slave_total_stat,
      title = TelebotConstants.total_stat_title,
    )

from deye_telebot.src.di.menu.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.all.telebot_menu_all_base import TelebotMenuAllBase
from deye_telebot.src.menu.deye.all.telebot_menu_all_base import TelebotMenuAllBase
from deye_telebot.src.menu.deye.registers.today_stat_registers import TodayStatRegisters
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.telebot_constants import TelebotConstants

class TelebotMenuAllTodayStat(TelebotMenuAllBase):
  def __init__(
    self,
    context: TelebotMenuContext,
  ) -> None:
    super().__init__(
      context = context,
      registers_class = TodayStatRegisters,
      all_command = TelebotMenuItem.deye_all_today_stat,
      master_command = TelebotMenuItem.deye_master_today_stat,
      slave_command = TelebotMenuItem.deye_slave_today_stat,
      title = TelebotConstants.today_stat_title,
    )

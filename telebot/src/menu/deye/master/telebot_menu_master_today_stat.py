from telebot.async_telebot import AsyncTeleBot

from src.telebot_constants import TelebotConstants
from src.menu.telebot_menu_item import TelebotMenuItem
from src.menu.deye.registers.today_stat_registers import TodayStatRegisters
from src.menu.deye.master.telebot_menu_master_base import TelebotMenuMasterBase

class TelebotMenuMasterTodayStat(TelebotMenuMasterBase):
  def __init__(
    self,
    bot: AsyncTeleBot,
  ):
    super().__init__(
      bot = bot,
      registers_class = TodayStatRegisters,
      all_command = TelebotMenuItem.deye_all_today_stat,
      master_command = TelebotMenuItem.deye_master_today_stat,
      slave_command = TelebotMenuItem.deye_slave_today_stat,
      title = TelebotConstants.today_stat_title,
    )

from telebot.async_telebot import AsyncTeleBot

from src.telebot_constants import TelebotConstants
from src.menu.telebot_menu_item import TelebotMenuItem
from src.menu.deye.master.telebot_menu_master_base import TelebotMenuMasterBase
from src.menu.deye.registers.total_stat_registers import TotalStatRegisters

class TelebotMenuMasterTotalStat(TelebotMenuMasterBase):
  def __init__(
    self,
    bot: AsyncTeleBot,
  ):
    super().__init__(
      bot = bot,
      registers_class = TotalStatRegisters,
      all_command = TelebotMenuItem.deye_all_total_stat,
      master_command = TelebotMenuItem.deye_master_total_stat,
      slave_command = TelebotMenuItem.deye_slave_total_stat,
      title = TelebotConstants.total_stat_title,
    )

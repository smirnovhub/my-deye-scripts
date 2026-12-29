from telebot.async_telebot import AsyncTeleBot

from deye_telebot.src.menu.deye.master.telebot_menu_master_base import TelebotMenuMasterBase
from deye_telebot.src.menu.deye.registers.master_info_registers import MasterInfoRegisters
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem

class TelebotMenuMasterInfo(TelebotMenuMasterBase):
  def __init__(
    self,
    bot: AsyncTeleBot,
  ) -> None:
    super().__init__(
      bot = bot,
      registers_class = MasterInfoRegisters,
      all_command = TelebotMenuItem.deye_all_info,
      master_command = TelebotMenuItem.deye_master_info,
      slave_command = TelebotMenuItem.deye_slave_info,
    )

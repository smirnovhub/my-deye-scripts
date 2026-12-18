from telebot.async_telebot import AsyncTeleBot

from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.deye.registers.master_settings_registers import MasterSettingsRegisters
from deye_telebot.src.menu.deye.master.settings.telebot_menu_base_settings import TelebotMenuBaseSettings

class TelebotMenuMasterSettings(TelebotMenuBaseSettings):
  def __init__(
    self,
    bot: AsyncTeleBot,
  ):
    super().__init__(
      bot = bot,
      registers_class = MasterSettingsRegisters,
      main_command = TelebotMenuItem.deye_master_settings,
      all_command = TelebotMenuItem.deye_all_settings,
      master_command = TelebotMenuItem.deye_master_settings,
    )

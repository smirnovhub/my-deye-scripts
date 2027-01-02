from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.master.settings.telebot_menu_base_settings import TelebotMenuBaseSettings
from deye_telebot.src.menu.deye.registers.all_settings_registers import AllSettingsRegisters
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem

class TelebotMenuAllSettings(TelebotMenuBaseSettings):
  def __init__(
    self,
    context: TelebotMenuContext,
  ) -> None:
    super().__init__(
      context = context,
      registers_class = AllSettingsRegisters,
      main_command = TelebotMenuItem.deye_all_settings,
      all_command = TelebotMenuItem.deye_all_settings,
      master_command = TelebotMenuItem.deye_master_settings,
    )

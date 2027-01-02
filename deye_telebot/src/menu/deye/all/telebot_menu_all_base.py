import telebot

from typing import List, Type

from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye_telebot.src.choices.telebot_command_choice import CommandChoice
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.navigator.buttons.telebot_buttons import BreakButtonNode
from deye_telebot.src.telebot_constants import TelebotConstants

class TelebotMenuAllBase(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
    registers_class: Type[DeyeRegisters],
    all_command: TelebotMenuItem,
    master_command: TelebotMenuItem,
    slave_command: TelebotMenuItem,
    title: str = TelebotConstants.default_title,
  ) -> None:
    super().__init__(context)
    self.deye_loggers = context.deye_loggers
    self.deye_helper = context.deye_helper
    self.registers_class = registers_class
    self.all_command = all_command
    self.master_command = master_command
    self.slave_command = slave_command
    self.title = title

  @property
  def command(self) -> TelebotMenuItem:
    return self.all_command

  def get_commands(self) -> List[telebot.types.BotCommand]:
    return [
      telebot.types.BotCommand(
        command = self.command.command.format(self.deye_loggers.accumulated_registers_prefix),
        description = self.command.description.format(self.deye_loggers.accumulated_registers_prefix.title()),
      )
    ]

  async def process_message(self, message: telebot.types.Message) -> None:
    if message.from_user is None:
      raise ValueError("message.from_user is None")

    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      loggers = self.deye_loggers.loggers,
      register_creator = lambda prefix: self.registers_class(prefix = prefix),
      **TelebotDeyeHelper.holder_kwargs,
    )

    try:
      await holder.read_registers()
    finally:
      holder.disconnect()

    choices = self.deye_helper.get_choices_of_inverters(
      user_id = message.from_user.id,
      all_command = self.all_command,
      master_command = self.master_command,
      slave_command = self.slave_command,
    )

    registers = holder.accumulated_registers

    # add button for time sync if needed
    if abs(registers.inverter_system_time_diff_register.value
           ) > TelebotConstants.inverter_system_time_need_sync_difference.total_seconds():
      # add line break for keyboard
      choices[BreakButtonNode.row_break_str] = BreakButtonNode.row_break_str
      # add time sync command
      choices[TelebotConstants.sync_inverter_time_button_name] = f"/{TelebotMenuItem.deye_sync_time.command}"

    info = self.deye_helper.get_register_values(registers.all_registers)

    await CommandChoice.ask_command_choice(
      self.bot,
      message.chat.id,
      f"<b>{self.title}: {self.deye_loggers.accumulated_registers_prefix}</b>\n{info}",
      choices,
      max_per_row = 2,
    )

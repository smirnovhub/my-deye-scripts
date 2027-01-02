import telebot

from typing import List, Type

from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye_telebot.src.choices.telebot_command_choice import CommandChoice
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync

class TelebotMenuBaseSettings(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
    registers_class: Type[DeyeRegisters],
    main_command: TelebotMenuItem,
    all_command: TelebotMenuItem,
    master_command: TelebotMenuItem,
  ) -> None:
    super().__init__(context)
    self.deye_loggers = context.deye_loggers
    self.deye_helper = context.deye_helper
    self.registers_class = registers_class
    self.main_command = main_command
    self.all_command = all_command
    self.master_command = master_command

  @property
  def command(self) -> TelebotMenuItem:
    return self.main_command

  def get_commands(self) -> List[telebot.types.BotCommand]:
    name = self.deye_loggers.master.name if self.main_command == self.master_command else self.deye_loggers.accumulated_registers_prefix
    return [
      telebot.types.BotCommand(
        command = self.command.command.format(name),
        description = self.command.description.format(name.title()),
      ),
    ]

  async def process_message(self, message: telebot.types.Message) -> None:
    if message.from_user is None:
      raise ValueError("message.from_user is None")

    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      loggers = [self.deye_loggers.master] if self.main_command == self.master_command else self.deye_loggers.loggers,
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
      slave_command = None,
    )

    if self.main_command == self.master_command:
      info = self.deye_helper.get_register_values(holder.master_registers.all_registers)
      inverter_name = self.deye_loggers.master.name.title()
    else:
      info = self.deye_helper.get_register_values(holder.accumulated_registers.all_registers)
      inverter_name = self.deye_loggers.accumulated_registers_prefix.title()

    await CommandChoice.ask_command_choice(
      self.bot,
      message.chat.id,
      f"<b>{inverter_name} settings:</b>\n{info}",
      choices,
      max_per_row = 2,
    )

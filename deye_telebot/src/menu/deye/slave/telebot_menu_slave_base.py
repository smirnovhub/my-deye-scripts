import re
import telebot

from telebot.async_telebot import AsyncTeleBot

from typing import List, Type

from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye_telebot.src.choices.telebot_command_choice import CommandChoice
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.navigator.buttons.telebot_buttons import BreakButtonNode
from deye_telebot.src.telebot_constants import TelebotConstants

class TelebotMenuSlaveTotalBase(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    bot: AsyncTeleBot,
    registers_class: Type[DeyeRegisters],
    all_command: TelebotMenuItem,
    master_command: TelebotMenuItem,
    slave_command: TelebotMenuItem,
    title: str = TelebotConstants.default_title,
  ) -> None:
    super().__init__(bot)
    self.registers_class = registers_class
    self.all_command = all_command
    self.master_command = master_command
    self.slave_command = slave_command
    self.title = title

  @property
  def command(self) -> TelebotMenuItem:
    return self.slave_command

  def get_commands(self) -> List[telebot.types.BotCommand]:
    commands = []
    for logger in self.loggers.loggers:
      if logger.name != self.loggers.master.name:
        commands.append(
          telebot.types.BotCommand(
            command = self.command.command.format(logger.name),
            description = self.command.description.format(logger.name.title()),
          ))
    return commands

  async def process_message(self, message: telebot.types.Message) -> None:
    if message.from_user is None:
      raise ValueError("message.from_user is None")

    if message.text is None:
      raise ValueError("message.text is None")

    command_name = message.text.lstrip("/")

    pattern = re.compile(self.slave_command.command.replace("{0}", r"(.+)"))
    match = pattern.fullmatch(command_name)
    slave_name = match.group(1) if match else command_name

    logger = self.loggers.get_logger_by_name(slave_name)
    if logger is None:
      await self.bot.send_message(message.chat.id, f"Logger with name {slave_name} not found")
      return

    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      loggers = [logger],
      register_creator = lambda prefix: self.registers_class(prefix = prefix),
      **TelebotDeyeHelper.holder_kwargs,
    )

    try:
      await holder.read_registers()
    except Exception as e:
      await self.bot.send_message(
        message.chat.id,
        str(e),
      )
      return
    finally:
      holder.disconnect()

    choices = TelebotDeyeHelper.get_choices_of_inverters(
      user_id = message.from_user.id,
      all_command = self.all_command,
      master_command = self.master_command,
      slave_command = self.slave_command,
    )

    registers = holder.all_registers[slave_name]

    if abs(registers.inverter_system_time_diff_register.value
           ) > TelebotConstants.inverter_system_time_need_sync_difference.total_seconds():
      # add line break for keyboard
      choices[BreakButtonNode.row_break_str] = BreakButtonNode.row_break_str
      # add time sync command
      choices[TelebotConstants.sync_inverter_time_button_name] = f"/{TelebotMenuItem.deye_sync_time.command}"

    info = TelebotDeyeHelper.get_register_values(registers.all_registers)

    await CommandChoice.ask_command_choice(
      self.bot,
      message.chat.id,
      f"<b>{self.title}: {slave_name}</b>\n{info}",
      choices,
      max_per_row = 2,
    )

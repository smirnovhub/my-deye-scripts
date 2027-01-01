import telebot

from telebot.async_telebot import AsyncTeleBot

from datetime import datetime

from deye.src.registers.deye_custom_single_registers import DeyeCustomSingleRegisters
from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye.src.utils.deye_utils import DeyeUtils
from deye_telebot.src.choices.telebot_command_choice import CommandChoice
from deye_telebot.src.choices.telebot_user_choices import UserChoices
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotMenuSyncTime(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    bot: AsyncTeleBot,
  ) -> None:
    super().__init__(bot = bot)

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.deye_sync_time

  async def process_message(self, message: telebot.types.Message) -> None:
    if message.from_user is None:
      raise ValueError("message.from_user is None")

    registers = DeyeRegisters()
    register = registers.inverter_system_time_register

    if not self.auth_helper.is_writable_register_allowed(message.from_user.id, register.name):
      available_registers = TelebotDeyeHelper.get_available_registers(
        registers,
        self.auth_helper,
        message.from_user.id,
      )

      await self.bot.send_message(
        message.chat.id,
        f"You can't change <b>{register.description}</b>. "
        f"Available registers to change:\n{available_registers}",
        parse_mode = "HTML",
      )
      return

    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      loggers = [self.loggers.master],
      register_creator = lambda prefix: DeyeCustomSingleRegisters(register, prefix),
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

    if not isinstance(register.value, datetime):
      await self.bot.send_message(
        message.chat.id,
        f"Register type is not {datetime.__name__}",
      )
      return

    now = DeyeUtils.get_current_time().strftime(DeyeUtils.time_format_str)
    time_diff = register.value - DeyeUtils.get_current_time()
    diff_seconds = abs(time_diff.total_seconds())
    if diff_seconds > TelebotConstants.inverter_system_time_too_big_difference.total_seconds():
      result = await UserChoices.ask_confirmation(
        self.bot,
        message.chat.id,
        f"<b>Warning!</b> "
        f"Difference between inverter time and current time is too big:\n"
        f"Current time: <b>{now}</b>\n"
        f"Inverter time: <b>{register.value.strftime(DeyeUtils.time_format_str)}</b>\n"
        f"The difference is about {diff_seconds} seconds.\n"
        f"<b>Are you sure to sync inverter time?</b>",
      )
      await self._on_confirmation(register, message.chat.id, result)
    elif diff_seconds > TelebotConstants.inverter_system_time_need_sync_difference.total_seconds():
      await self._on_confirmation(register, message.chat.id, True)
    else:
      await self.bot.send_message(
        message.chat.id,
        "The inverter time is already synced",
      )

  async def _on_confirmation(
    self,
    register: DeyeRegister,
    chat_id: int,
    result: bool,
  ) -> None:
    if not result:
      await self.bot.send_message(chat_id, "Time sync cancelled")
      return

    try:
      old_value = register.value
      value = DeyeUtils.get_current_time().strftime(DeyeUtils.time_format_str)

      # should be local to avoid issues with locks
      holder = DeyeRegistersHolderAsync(
        loggers = [self.loggers.master],
        register_creator = None,
        **TelebotDeyeHelper.holder_kwargs,
      )

      try:
        await holder.write_register(
          register,
          value,
          validate_after_write = True,
        )
      finally:
        holder.disconnect()

      text = (f"<b>{register.description}</b> changed from {old_value} "
              f"to {value} {register.suffix}")

      sent = await CommandChoice.ask_command_choice(
        self.bot,
        chat_id,
        text,
        {TelebotConstants.undo_button_name: f"/{register.name} {old_value}"},
        max_per_row = 2,
      )

      await TelebotUtils.remove_inline_buttons_with_delay(
        bot = self.bot,
        chat_id = chat_id,
        message_id = sent.message_id,
        delay = TelebotConstants.undo_button_remove_delay,
      )

    except Exception as e:
      self.logger.exception("Time sync error")
      await self.bot.send_message(
        chat_id,
        str(e),
      )

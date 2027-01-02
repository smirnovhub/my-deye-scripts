import telebot

from typing import Any, Awaitable, Callable, List, Optional
from datetime import datetime

from common.exceptions.deye_exceptions import DeyeValueException
from deye.src.registers.deye_custom_single_registers import DeyeCustomSingleRegisters
from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye.src.registers.enum.deye_base_enum import DeyeBaseEnum
from deye_telebot.src.choices.telebot_command_choice import CommandChoice
from deye_telebot.src.choices.telebot_user_choices import UserChoices
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.telebot_async_step_manager import TelebotAsyncStepManager
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.telebot_fake_message import TelebotFakeMessage
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotMenuWritableRegisters(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
    user_choices: UserChoices,
  ) -> None:
    super().__init__(context)
    self._deye_loggers = context.deye_loggers
    self._deye_helper = context.deye_helper
    self._user_choices = user_choices

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.deye_writable_registers

  async def process_message(self, message: telebot.types.Message) -> None:
    raise NotImplementedError("Method is not implemented")

  def get_commands(self) -> List[telebot.types.BotCommand]:
    commands = []
    registers = DeyeRegisters()

    registers_to_skip: List[str] = [
      registers.time_of_use_power_register.name,
      registers.time_of_use_soc_register.name,
      registers.battery_shutdown_soc_register.name,
      registers.battery_low_batt_soc_register.name,
      registers.battery_restart_soc_register.name,
    ]

    for register in registers.read_write_registers:
      # Don't need these registers because we
      # already have separated features for it
      if register.name in registers_to_skip:
        continue

      command_name = self.command.command.format(register.name)
      command_description = self.command.description.format(register.description)
      commands.append(telebot.types.BotCommand(command = command_name, description = command_description))

    return commands

  def register_handlers(self) -> None:
    registers = DeyeRegisters()

    for register in registers.read_write_registers:
      self._register_writable_register_handler(registers, register)

  def _register_writable_register_handler(
    self,
    registers: DeyeRegisters,
    register: DeyeRegister,
  ) -> None:
    register_name = register.name

    async def step2(message: telebot.types.Message, message_id: int, registers: DeyeRegisters) -> None:
      await self.process_read_write_register_step2(message, message_id, registers, register_name)

    async def handler(message: telebot.types.Message) -> None:
      await self.process_read_write_register_step1(message, registers, register_name, step2)

    self.bot.message_handler(commands = [register_name])(handler)

  def create_keyboard_for_register(
    self,
    registers: DeyeRegisters,
    register: DeyeRegister,
  ) -> Optional[telebot.types.InlineKeyboardMarkup]:
    if isinstance(register.value, datetime) and register.name == registers.inverter_system_time_register.name:
      time_diff = register.value - datetime.now()
      diff_seconds = int(abs(time_diff.total_seconds()))
      if diff_seconds > TelebotConstants.inverter_system_time_need_sync_difference.total_seconds():
        return self._deye_helper.build_keyboard_for_register(register, [
          {
            TelebotConstants.sync_inverter_time_button_name: f"/{TelebotMenuItem.deye_sync_time.command}"
          },
        ])
      else:
        return None

    return self._deye_helper.get_keyboard_for_register(registers, register)

  async def process_read_write_register_step1(
    self,
    message: telebot.types.Message,
    registers: DeyeRegisters,
    register_name: str,
    next_step_callback: Callable[[telebot.types.Message, int, DeyeRegisters], Awaitable[None]],
  ) -> None:
    if not await self.is_authorized(message):
      return

    if message.from_user is None:
      raise ValueError("message.from_user is None")

    if message.text is None:
      raise ValueError("message.text is None")

    register = registers.get_register_by_name(register_name)
    if register is None:
      await self.bot.send_message(message.chat.id, f"Register {register_name} not found")
      TelebotAsyncStepManager.clear_step_handler_by_chat_id(message.chat.id)
      return

    if not self.auth_helper.is_writable_register_allowed(message.from_user.id, register_name):
      available_registers = self._deye_helper.get_available_registers(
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

    pos = message.text.find(" ")
    if message.from_user and pos != -1:
      param = message.text[pos + 1:].strip()
      if param:
        fake_message = TelebotFakeMessage(
          message,
          param,
          message.from_user,
        )

        await self.process_read_write_register_step2(
          fake_message,
          message.id,
          registers,
          register_name,
        )
        return

    try:
      text = await self.get_register_value(register)
      keyboard = self.create_keyboard_for_register(registers, register)
      sent = await self.bot.send_message(
        message.chat.id,
        text,
        reply_markup = keyboard,
        parse_mode = "HTML",
      )
      TelebotAsyncStepManager.clear_step_handler_by_chat_id(message.chat.id)
      TelebotAsyncStepManager.register_next_step_handler(message, next_step_callback, sent.message_id, registers)
    except Exception as e:
      self.logger.exception("Register write error")
      await self.bot.send_message(
        message.chat.id,
        str(e),
      )

  async def process_read_write_register_step2(
    self,
    message: telebot.types.Message,
    message_id: int,
    registers: DeyeRegisters,
    register_name: str,
  ) -> None:
    if not await self.is_authorized(message):
      return

    # remove buttons from previous message
    await TelebotUtils.remove_inline_buttons_with_delay(
      bot = self.bot,
      chat_id = message.chat.id,
      message_id = message_id,
      delay = TelebotConstants.buttons_remove_delay,
    )

    if not message.text:
      await self.bot.send_message(message.chat.id, "Register value is empty")
      return

    # if we received new command, process it
    if await TelebotUtils.forward_next(self.bot, message):
      return

    register = registers.get_register_by_name(register_name)
    if register is None:
      await self.bot.send_message(message.chat.id, f"Register {register_name} not found")
      TelebotAsyncStepManager.clear_step_handler_by_chat_id(message.chat.id)
      return

    try:
      await self.write_register(register, message)
    except Exception as e:
      self.logger.exception("Register write error")
      await self.bot.send_message(
        message.chat.id,
        str(e),
      )

  async def get_register_value(self, register: DeyeRegister) -> str:
    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      loggers = [self._deye_loggers.master],
      register_creator = lambda prefix: DeyeCustomSingleRegisters(register, prefix),
      **TelebotDeyeHelper.holder_kwargs,
    )

    try:
      await holder.read_registers()
    finally:
      holder.disconnect()

    suffix = f" {register.suffix}".rstrip()
    result = f"Current <b>{register.description}</b> value: {register.pretty_value}{suffix}\n"

    if register.min_value != register.max_value:
      result += f"Enter new value (from {register.min_value} to {register.max_value}):"
    else:
      result += "Enter new value:"

    return result

  async def write_register(
    self,
    register: DeyeRegister,
    message: telebot.types.Message,
  ) -> None:
    if message.text is None:
      raise DeyeValueException("Message text is empty")

    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      loggers = [self._deye_loggers.master],
      register_creator = lambda prefix: DeyeCustomSingleRegisters(register, prefix),
      **TelebotDeyeHelper.holder_kwargs,
    )

    try:
      await holder.read_registers()

      value: Any = 0

      if isinstance(register.value, int):
        try:
          value = int(message.text)
        except Exception:
          raise DeyeValueException(f"Value should be int from {register.min_value} to {register.max_value}")
        if register.value == value:
          raise self.get_nothing_changed_exception(register)
      elif isinstance(register.value, float):
        try:
          value = float(message.text)
        except Exception:
          raise DeyeValueException(f"Value should be float from {register.min_value} to {register.max_value}")
        if register.value == value:
          raise self.get_nothing_changed_exception(register)
      elif isinstance(register.value, DeyeBaseEnum):
        value = register.value.parse(message.text)
        if register.value == value:
          raise self.get_nothing_changed_exception(register)
      else:
        value = str(message.text)

      if isinstance(value, DeyeBaseEnum) and value.is_unknown:
        raise DeyeValueException(f"Enum value for <b>{register.description}</b> is unknown")

      if str(register.value) == message.text:
        raise self.get_nothing_changed_exception(register)

      old_value = register.value
      old_pretty_value = register.pretty_value

      is_undo_button_pressed = TelebotUtils.get_inline_button_by_text(
        message,
        TelebotConstants.undo_button_name,
      ) is not None

      if isinstance(value, DeyeBaseEnum) and not is_undo_button_pressed:
        suffix = f" {register.suffix}".rstrip()
        result = await self._user_choices.ask_confirmation(
          message.chat.id,
          f"Do you really want to change <b>{register.description}</b> "
          f"to {value.pretty}{suffix}?",
        )

        if not result:
          await self.bot.send_message(message.chat.id, "Nothing changed")
          return

        try:
          await holder.write_register(
            register,
            value,
            validate_after_write = True,
          )

          await self.print_result_after_write_register(
            register,
            message,
            old_value = old_value,
            old_pretty_value = old_pretty_value,
          )
        except Exception as e:
          self.logger.exception("Register write error")
          await self.bot.send_message(
            message.chat.id,
            str(e),
          )
        finally:
          holder.disconnect()

        return

      await holder.write_register(
        register,
        value,
        validate_after_write = True,
      )

      await self.print_result_after_write_register(
        register,
        message,
        old_value = old_value,
        old_pretty_value = old_pretty_value,
      )

    finally:
      holder.disconnect()

  async def print_result_after_write_register(
    self,
    register: DeyeRegister,
    message: telebot.types.Message,
    old_value: Any,
    old_pretty_value: str,
  ) -> None:
    suffix = f" {register.suffix}".rstrip()
    text = (f"<b>{register.description}</b> changed from {old_pretty_value} "
            f"to {register.pretty_value}{suffix}")

    pretty = str(old_value) if isinstance(old_value, DeyeBaseEnum) else old_pretty_value

    is_undo_button_pressed = TelebotUtils.get_inline_button_by_text(
      message,
      TelebotConstants.undo_button_name,
    ) is not None

    if old_value != register.value and not is_undo_button_pressed:
      sent = await CommandChoice.ask_command_choice(
        self.bot,
        message.chat.id,
        text,
        {TelebotConstants.undo_button_name: f"/{register.name} {pretty}"},
        max_per_row = 2,
      )

      await TelebotUtils.remove_inline_buttons_with_delay(
        bot = self.bot,
        chat_id = message.chat.id,
        message_id = sent.message_id,
        delay = TelebotConstants.undo_button_remove_delay,
      )
    else:
      await self.bot.send_message(message.chat.id, text, parse_mode = "HTML")

  def get_nothing_changed_exception(self, register: DeyeRegister) -> Exception:
    suffix = f" {register.suffix}".rstrip()
    return DeyeValueException(f"New value ({register.pretty_value}{suffix}) is "
                              "the same as old value. Nothing changed")

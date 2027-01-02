import telebot

from telebot.async_telebot import AsyncTeleBot

from typing import Dict, Union

from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.telebot_async_step_manager import TelebotAsyncStepManager
from deye_telebot.src.telebot_constants import TelebotConstants
from deye_telebot.src.telebot_utils import TelebotUtils

class CommandChoice:
  def __init__(
    self,
    bot: AsyncTeleBot,
    async_step_manager: TelebotAsyncStepManager,
  ) -> None:
    self._bot = bot
    self._async_step_manager = async_step_manager

  async def ask_command_choice(
    self,
    chat_id: int,
    text: Union[str, telebot.types.InputRichMessage],
    options: Dict[str, str],
    max_per_row: int = 5,
  ) -> telebot.types.Message:
    """
    Sends a message with an inline keyboard for the user to select from
    multiple options, where keys are internal identifiers and values are labels.

    If the options dictionary is empty, sends the message without a keyboard.

    Stores the callback function in a dictionary keyed by the message ID
    and clears any previous step handlers for the chat.

    Parameters:
      bot: TeleBot instance to send messages and handle input.
      chat_id: Target chat ID.
      text: Message displayed above the buttons.
      options: Dictionary mapping option keys to display labels.
      callback: Function to be called later with the chat ID and chosen key.
      max_per_row: Maximum buttons per row (default 5).
      wrong_choice_text: Message sent for invalid input (default "No such option").

    Returns:
      telebot.types.Message: The message object that was sent to the chat.
    """
    if not options:
      if isinstance(text, telebot.types.InputRichMessage):
        return await self._bot.send_rich_message(
          chat_id,
          text,
        )
      else:
        return await self._bot.send_message(
          chat_id,
          text,
          parse_mode = "HTML",
        )

    buttons = [ButtonNode(
      text = key,
      data = val,
    ) for key, val in options.items()]

    keyboard = TelebotUtils.get_keyboard_for_buttons(
      buttons = buttons,
      max_per_row = max_per_row,
    )

    if isinstance(text, telebot.types.InputRichMessage):
      message = await self._bot.send_rich_message(
        chat_id,
        text,
        reply_markup = keyboard,
      )
    else:
      message = await self._bot.send_message(
        chat_id,
        text,
        reply_markup = keyboard,
        parse_mode = "HTML",
      )

    self._async_step_manager.clear_step_handler_by_chat_id(message.chat.id)
    self._async_step_manager.register_next_step_handler(
      message,
      self._user_command_choice_next_step_handler,
      self._bot,
      message.message_id,
    )

    return message

  async def _user_command_choice_next_step_handler(
    self,
    message: telebot.types.Message,
    bot: AsyncTeleBot,
    message_id: int,
  ) -> None:
    """
    Handles the user's response after an advanced choice message is sent.
    - Removes the inline keyboard from the original message.
    - If the user sent a command (text starting with '/'), forwards it to
      the normal command handler.
    - Otherwise, does not process input (callback handling is not included
      in this function).
    """
    await TelebotUtils.remove_inline_buttons_with_delay(
      bot = bot,
      chat_id = message.chat.id,
      message_id = message_id,
      delay = TelebotConstants.buttons_remove_delay,
    )

    # if we received new command, process it
    await TelebotUtils.forward_next(bot, message)

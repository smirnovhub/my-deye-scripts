import asyncio
import telebot

from telebot.async_telebot import AsyncTeleBot

from typing import List, Optional, Tuple, Union

from common.utils.app_logger import AppLogger
from deye_telebot.src.choices.telebot_user_choices_page import UserChoicePage
from deye_telebot.src.di.context.navigator_context import NavigatorContext
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class UserChoices:
  def __init__(
    self,
    bot: AsyncTeleBot,
    logger: AppLogger,
    navigator_context: NavigatorContext,
  ) -> None:
    self._bot = bot
    self._logger = logger
    self._navigator_context = navigator_context

  async def ask_confirmation(
    self,
    chat_id: int,
    text: Union[str, telebot.types.InputRichMessage],
  ) -> bool:
    yes_button = ButtonNode(text = "Yes")
    no_button = ButtonNode(text = "No")

    button = await self.ask_choice(
      chat_id = chat_id,
      text = text,
      options = [yes_button, no_button],
      accept_wrong_choice_from_user_input = True,
    )

    return button.text == yes_button.text

  async def ask_choice_with_message(
    self,
    chat_id: int,
    text: Union[str, telebot.types.InputRichMessage],
    options: List[ButtonNode],
    max_per_row: int = 5,
    accept_wrong_choice_from_user_input: bool = False,
    wrong_choice_text: str = "No such option",
    initial_message: Optional[telebot.types.Message] = None,
  ) -> Tuple[ButtonNode, telebot.types.Message]:
    navigator = TelebotPageNavigator(context = self._navigator_context)

    future = asyncio.get_running_loop().create_future()
    page = UserChoicePage(
      logger = self._logger,
      text = text,
      options = options,
      chat_id = chat_id,
      result_future = future,
      max_per_row = max_per_row,
      accept_wrong_choice_from_user_input = accept_wrong_choice_from_user_input,
      wrong_choice_text = wrong_choice_text,
    )

    navigator.register_page(page)

    prompt_message = await navigator.start(
      page = page,
      chat_id = chat_id,
      initial_message = initial_message,
    )

    button = await future
    return (button, prompt_message)

  async def ask_choice(
    self,
    chat_id: int,
    text: Union[str, telebot.types.InputRichMessage],
    options: List[ButtonNode],
    max_per_row: int = 5,
    accept_wrong_choice_from_user_input: bool = False,
    wrong_choice_text: str = "No such option",
    initial_message: Optional[telebot.types.Message] = None,
  ) -> ButtonNode:
    button, _ = await self.ask_choice_with_message(
      chat_id = chat_id,
      text = text,
      options = options,
      max_per_row = max_per_row,
      accept_wrong_choice_from_user_input = accept_wrong_choice_from_user_input,
      wrong_choice_text = wrong_choice_text,
      initial_message = initial_message,
    )

    return button

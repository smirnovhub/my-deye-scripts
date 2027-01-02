import asyncio

from typing import List
from telebot.async_telebot import AsyncTeleBot

from common.utils.app_logger import AppLogger
from deye_telebot.src.choices.telebot_advanced_choice_page import AdvancedChoicePage
from deye_telebot.src.di.context.navigator_context import NavigatorContext
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class AdvancedChoice:
  def __init__(
    self,
    bot: AsyncTeleBot,
    logger: AppLogger,
    navigator_context: NavigatorContext,
  ) -> None:
    self._bot = bot
    self._logger = logger
    self._navigator_context = navigator_context

  async def ask_advanced_choice(
    self,
    chat_id: int,
    text: str,
    options: List[ButtonNode],
    max_per_row: int = 5,
    max_lines_per_page: int = 5,
    add_cancel_button: bool = True,
    edit_message_with_user_selection: bool = False,
  ) -> ButtonNode:
    navigator = TelebotPageNavigator(context = self._navigator_context)

    future = asyncio.get_running_loop().create_future()
    page = AdvancedChoicePage(
      logger = self._logger,
      text = text,
      options = options,
      chat_id = chat_id,
      result_future = future,
      max_per_row = max_per_row,
      max_lines_per_page = max_lines_per_page,
      add_cancel_button = add_cancel_button,
      edit_message_with_user_selection = edit_message_with_user_selection,
    )

    navigator.register_page(page)

    await navigator.start(
      page = page,
      chat_id = chat_id,
    )

    # Wait until the user completes the selection and the callback is triggered
    return await future

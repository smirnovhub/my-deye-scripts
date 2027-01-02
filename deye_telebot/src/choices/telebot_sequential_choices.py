import asyncio
import telebot

from telebot.async_telebot import AsyncTeleBot

from typing import List, Union

from common.utils.app_logger import AppLogger
from deye_telebot.src.choices.telebot_sequential_choice_button import SequentialChoiceButton
from deye_telebot.src.choices.telebot_sequential_choices_page import SequentialChoicePage
from deye_telebot.src.di.context.navigator_context import NavigatorContext
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class SequentialChoices:
  def __init__(
    self,
    bot: AsyncTeleBot,
    logger: AppLogger,
    navigator_context: NavigatorContext,
  ) -> None:
    self._bot = bot
    self._logger = logger
    self._navigator_context = navigator_context

  async def ask_sequential_choices(
    self,
    chat_id: int,
    text: Union[str, telebot.types.InputRichMessage],
    root: SequentialChoiceButton,
  ) -> List[SequentialChoiceButton]:
    navigator = TelebotPageNavigator(context = self._navigator_context)

    future = asyncio.get_running_loop().create_future()
    page = SequentialChoicePage(
      logger = self._logger,
      text = text,
      root = root,
      chat_id = chat_id,
      result_future = future,
    )

    navigator.register_page(page)

    await navigator.start(
      page = page,
      chat_id = chat_id,
    )

    # Wait until the user completes the selection and the callback is triggered
    return await future

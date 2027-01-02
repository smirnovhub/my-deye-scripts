import asyncio

from datetime import timedelta
from telebot.async_telebot import AsyncTeleBot

from common.utils.app_logger import AppLogger
from deye_telebot.src.choices.countdown_with_cancel_page import CountdownWithCancelPage
from deye_telebot.src.di.context.navigator_context import NavigatorContext
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class CountdownWithCancel:
  def __init__(
    self,
    bot: AsyncTeleBot,
    logger: AppLogger,
    navigator_context: NavigatorContext,
  ) -> None:
    self._bot = bot
    self._logger = logger
    self._navigator_context = navigator_context

  async def show_countdown(
    self,
    chat_id: int,
    text: str,
    seconds: int,
  ) -> bool:
    navigator = TelebotPageNavigator(context = self._navigator_context)

    future = asyncio.get_running_loop().create_future()
    page = CountdownWithCancelPage(
      logger = self._logger,
      chat_id = chat_id,
      text = text,
      seconds = seconds,
      result_future = future,
    )

    navigator.register_page(page)

    await navigator.start(
      page = page,
      chat_id = chat_id,
      auto_update_period = timedelta(seconds = 1),
    )

    # Wait until the user completes the selection and the callback is triggered
    return await future

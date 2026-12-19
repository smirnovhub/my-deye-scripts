import asyncio

from datetime import timedelta
from telebot.async_telebot import AsyncTeleBot

from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator
from deye_telebot.src.choices.countdown_with_cancel_page import CountdownWithCancelPage

class CountdownWithCancel:
  @staticmethod
  async def show_countdown(
    bot: AsyncTeleBot,
    chat_id: int,
    text: str,
    seconds: int,
  ) -> bool:
    navigator = TelebotPageNavigator(
      bot,
      auto_update_period = timedelta(seconds = 1),
    )

    future = asyncio.get_running_loop().create_future()
    page = CountdownWithCancelPage(
      chat_id = chat_id,
      text = text,
      seconds = seconds,
      result_future = future,
    )

    navigator.register_page(page)

    await navigator.start(
      page = page,
      chat_id = chat_id,
    )

    # Wait until the user completes the selection and the callback is triggered
    return await future

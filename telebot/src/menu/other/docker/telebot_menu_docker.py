import html
import telebot

from typing import List
from datetime import timedelta

from telebot.async_telebot import AsyncTeleBot

from telebot_user_choices import UserChoices
from telebot_menu_item import TelebotMenuItem
from telebot_page_navigator import TelebotPageNavigator
from telebot_buttons import ButtonNode, CancelButtonNode
from telebot_menu_docker_ips_page import TelebotMenuDockerIPsPage
from telebot_menu_docker_created_page import TelebotMenuDockerCreatedPage
from telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from telebot_menu_docker_health_page import TelebotMenuDockerHealthPage

class TelebotMenuDocker(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    bot: AsyncTeleBot,
  ):
    super().__init__(bot)

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.docker

  async def process_message(self, message: telebot.types.Message) -> None:
    navigator = TelebotPageNavigator(
      self.bot,
      auto_update_period = timedelta(seconds = 15),
    )

    main_page = TelebotMenuDockerHealthPage()

    navigator.register_pages([
      main_page,
      TelebotMenuDockerIPsPage(),
      TelebotMenuDockerCreatedPage(),
    ])

    retry_text = "Retry"

    while True:
      try:
        await navigator.start(
          page = main_page,
          chat_id = message.chat.id,
        )
        break
      except Exception as e:
        options: List[ButtonNode] = [
          ButtonNode(text = retry_text),
          CancelButtonNode(),
        ]

        button = await UserChoices.ask_choice(
          bot = self.bot,
          chat_id = message.chat.id,
          text = html.escape(str(e)),
          options = options,
        )

        if button.text != retry_text:
          break

import html
import telebot

from typing import List
from datetime import timedelta

from telebot.async_telebot import AsyncTeleBot

from deye_telebot.src.choices.telebot_user_choices import UserChoices
from deye_telebot.src.menu.other.docker.docker_ui_state import DockerUiState
from deye_telebot.src.menu.other.docker.pages.telebot_menu_docker_created_page import TelebotMenuDockerCreatedPage
from deye_telebot.src.menu.other.docker.pages.telebot_menu_docker_health_page import TelebotMenuDockerHealthPage
from deye_telebot.src.menu.other.docker.pages.telebot_menu_docker_ips_page import TelebotMenuDockerIPsPage
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode, CancelButtonNode
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class TelebotMenuDocker(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    bot: AsyncTeleBot,
  ) -> None:
    super().__init__(bot)

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.docker

  async def process_message(self, message: telebot.types.Message) -> None:
    navigator = TelebotPageNavigator(
      self.bot,
      auto_update_period = timedelta(seconds = 15),
    )

    ui_state = DockerUiState(
      items_per_page = 10,
      current_page_index = 0,
    )

    main_page = TelebotMenuDockerHealthPage(ui_state)

    navigator.register_pages([
      main_page,
      TelebotMenuDockerIPsPage(ui_state),
      TelebotMenuDockerCreatedPage(ui_state),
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

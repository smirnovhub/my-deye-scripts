import telebot

from datetime import timedelta

from deye_telebot.src.di.context.navigator_context import NavigatorContext
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.other.docker.docker_ui_state import DockerUiState
from deye_telebot.src.menu.other.docker.pages.telebot_menu_docker_created_page import TelebotMenuDockerCreatedPage
from deye_telebot.src.menu.other.docker.pages.telebot_menu_docker_health_page import TelebotMenuDockerHealthPage
from deye_telebot.src.menu.other.docker.pages.telebot_menu_docker_ips_page import TelebotMenuDockerIPsPage
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class TelebotMenuDocker(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
    navigator_context: NavigatorContext,
  ) -> None:
    super().__init__(context)
    self._navigator_context = navigator_context

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.docker

  async def process_message(self, message: telebot.types.Message) -> None:
    navigator = TelebotPageNavigator(context = self._navigator_context)

    ui_state = DockerUiState(
      items_per_page = 10,
      current_page_index = 0,
    )

    main_page = TelebotMenuDockerHealthPage(
      logger = self.logger,
      ui_state = ui_state,
    )

    navigator.register_pages([
      main_page,
      TelebotMenuDockerIPsPage(
        logger = self.logger,
        ui_state = ui_state,
      ),
      TelebotMenuDockerCreatedPage(
        logger = self.logger,
        ui_state = ui_state,
      ),
    ])

    await navigator.start(
      page = main_page,
      chat_id = message.chat.id,
      auto_update_period = timedelta(seconds = 15),
    )

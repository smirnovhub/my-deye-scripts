import telebot

from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.graphs.deye_graphs_data_provider import DeyeGraphsDataProvider
from deye_telebot.src.menu.deye.graphs.pages.deye_graphs_graph_name_page import DeyeGraphsGraphNamePage
from deye_telebot.src.menu.deye.graphs.pages.deye_graphs_group_page import DeyeGraphsGroupPage
from deye_telebot.src.menu.deye.graphs.pages.deye_graphs_inverter_page import DeyeGraphsInverterPage
from deye_telebot.src.menu.deye.graphs.pages.deye_graphs_main_page import DeyeGraphsMainPage
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class TelebotMenuGraphs(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
  ) -> None:
    super().__init__(context)
    self._provider = DeyeGraphsDataProvider()

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.deye_graphs

  async def process_message(self, message: telebot.types.Message) -> None:
    await self._provider.check_graph_server_available()

    graph_dates = await self._provider.load_graph_dates()
    if not graph_dates:
      raise ValueError("Graph list is empty")

    navigator = TelebotPageNavigator(
      bot = self.bot,
      logger = self.logger,
    )

    title = "Deye graphs:"
    main_page = DeyeGraphsMainPage(
      logger = self.logger,
      provider = self._provider,
      title = title,
    )

    navigator.register_pages([
      main_page,
      DeyeGraphsInverterPage(
        logger = self.logger,
        provider = self._provider,
        title = title,
      ),
      DeyeGraphsGroupPage(
        logger = self.logger,
        provider = self._provider,
        title = title,
      ),
      DeyeGraphsGraphNamePage(
        logger = self.logger,
        provider = self._provider,
        title = title,
      ),
    ])

    await navigator.start(
      page = main_page,
      chat_id = message.chat.id,
    )

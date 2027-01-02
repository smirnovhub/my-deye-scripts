import telebot

from enum import Enum
from typing import List, Union

from common.graphs.deye_graph_data import DeyeGraphData
from common.graphs.deye_graph_group_data import DeyeGraphGroupData
from common.utils.app_logger import AppLogger
from deye_telebot.src.menu.deye.graphs.deye_graphs_data_provider import DeyeGraphsDataProvider
from deye_telebot.src.menu.deye.graphs.pages.deye_graphs_page_type import DeyeGraphsPageType
from deye_telebot.src.navigator.buttons.telebot_buttons import BackButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import BreakButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import CancelButtonNode
from deye_telebot.src.navigator.telebot_navigation_page import ButtonHandler
from deye_telebot.src.navigator.telebot_navigation_page import TelebotNavigationPage
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator
from deye_telebot.src.telebot_progress_message import TelebotProgressMessage

class DeyeGraphsGraphNamePage(TelebotNavigationPage):
  def __init__(
    self,
    logger: AppLogger,
    progress_message: TelebotProgressMessage,
    provider: DeyeGraphsDataProvider,
    title: str,
  ) -> None:
    super().__init__(logger)
    self._progress_message = progress_message
    self._provider = provider
    self._title = title

  @property
  def page_type(self) -> Enum:
    return DeyeGraphsPageType.graph_name

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return "Select graph:"

  def create_buttons(self) -> None:
    graphs: List[DeyeGraphData] = []
    groups: List[DeyeGraphGroupData] = []

    for inverter in self._provider.inverters:
      if inverter.inverter == self._provider.selected_inverter:
        groups = inverter.groups
        break

    for group in groups:
      if group.group == self._provider.selected_group:
        graphs = group.graphs
        break

    for index, graph in enumerate(graphs):
      if (index % 2) == 0:
        self.register_button(BreakButtonNode())

      title = graph.description.replace("Inverter ", "")

      self.register_button(
        ButtonNode(title),
        self._create_graph_handler(graph = graph),
      )

    self.register_button(BreakButtonNode())
    self.register_button(BackButtonNode(), self._handle_back)
    self.register_button(CancelButtonNode(), self._handle_cancel)

  def get_goodbye_message(self) -> Union[str, telebot.types.InputRichMessage]:
    return f"{self._title} cancel"

  async def _handle_back(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(DeyeGraphsPageType.group)

  async def _handle_cancel(self, navigator: TelebotPageNavigator) -> None:
    await navigator.stop(f"{self._title} cancel")

  def _create_graph_handler(self, graph: DeyeGraphData) -> ButtonHandler:
    async def handler(navigator: TelebotPageNavigator) -> None:
      chat_id = navigator.chat_id
      bot = navigator.bot

      if not chat_id:
        await navigator.stop(f"{self._title} chat id is not set")
        return

      await navigator.stop(f"{self._title} {graph.description}")

      await self._progress_message.show(
        chat_id = chat_id,
        text = "Creating graph",
      )

      try:
        selected_date = self._provider.selected_date
        selected_inverter = self._provider.selected_inverter

        image_file = await self._provider.get_graph_image(
          graph_date = selected_date,
          inverter = selected_inverter,
          graph_name = graph.name,
        )

        await self._progress_message.hide(chat_id = chat_id)

        # Send the file as a document
        await bot.send_document(
          chat_id = chat_id,
          document = image_file,
        )
      except Exception as e:
        await bot.send_message(
          chat_id = chat_id,
          text = str(e),
        )
      finally:
        await self._progress_message.hide(chat_id)

    return handler

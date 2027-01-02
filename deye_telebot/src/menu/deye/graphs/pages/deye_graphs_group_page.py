import telebot

from enum import Enum
from typing import List, Union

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

class DeyeGraphsGroupPage(TelebotNavigationPage):
  def __init__(
    self,
    logger: AppLogger,
    provider: DeyeGraphsDataProvider,
    title: str,
  ) -> None:
    super().__init__(logger)
    self._provider = provider
    self._title = title

  @property
  def page_type(self) -> Enum:
    return DeyeGraphsPageType.group

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return "Select group:"

  def create_buttons(self) -> None:
    groups: List[DeyeGraphGroupData] = []

    for inverter in self._provider.inverters:
      if inverter.inverter == self._provider.selected_inverter:
        groups = inverter.groups
        break

    for index, group in enumerate(groups):
      if (index % 2) == 0:
        self.register_button(BreakButtonNode())

      self.register_button(
        ButtonNode(group.group),
        self._create_navigation_handler(group = group.group),
      )

    self.register_button(BreakButtonNode())
    self.register_button(BackButtonNode(), self._handle_back)
    self.register_button(CancelButtonNode(), self._handle_cancel)

  async def _handle_back(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(DeyeGraphsPageType.inverter)

  async def _handle_cancel(self, navigator: TelebotPageNavigator) -> None:
    await navigator.stop(f"{self._title} cancel")

  def _create_navigation_handler(self, group: str) -> ButtonHandler:
    async def handler(navigator: TelebotPageNavigator) -> None:
      self._provider.set_selected_group(group)
      await navigator.navigate(DeyeGraphsPageType.graph_name)

    return handler

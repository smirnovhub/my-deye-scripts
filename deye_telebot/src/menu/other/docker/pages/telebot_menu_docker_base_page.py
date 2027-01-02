import telebot

from abc import ABC, abstractmethod
from typing import Any, List, Union, Generic, TypeVar

from common.utils.app_logger import AppLogger
from deye_telebot.src.menu.other.docker.docker_container_dto import DockerContainerDto
from deye_telebot.src.menu.other.docker.docker_containers_helper import DockerContainersHelper
from deye_telebot.src.menu.other.docker.docker_ui_state import DockerUiState
from deye_telebot.src.menu.other.docker.pages.docker_page_type import DockerPageType
from deye_telebot.src.navigator.buttons.telebot_buttons import BreakButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import CancelButtonNode
from deye_telebot.src.navigator.telebot_navigation_page import TelebotNavigationPage
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

RowDtoT = TypeVar("RowDtoT")

class TelebotMenuDockerBasePage(TelebotNavigationPage, ABC, Generic[RowDtoT]):
  def __init__(
    self,
    logger: AppLogger,
    ui_state: DockerUiState,
  ) -> None:
    super().__init__(logger)
    self._ui_state = ui_state
    self._rows: List[RowDtoT] = []
    self._texts: List[telebot.types.InputRichBlock] = []
    self._containers_helper = DockerContainersHelper(logger)

  @property
  def total_pages(self) -> int:
    if not self._rows:
      return 1
    return (len(self._rows) + self._ui_state.items_per_page - 1) // self._ui_state.items_per_page

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return telebot.types.InputRichMessage(blocks = self._texts)

  async def on_start(self) -> None:
    await self._reload_rows()
    self._texts = self.build_telegram_table()

  async def on_navigate(
    self,
    navigator: TelebotPageNavigator,
    **kwargs: Any,
  ) -> None:
    await self._reload_rows()
    self._texts = self.build_telegram_table()

  async def on_auto_update(self, navigator: TelebotPageNavigator) -> None:
    await self._reload_rows()
    self._texts = self.build_telegram_table()
    await navigator.update()

  def create_buttons(self) -> None:
    if self.total_pages > 1:
      self.register_button(ButtonNode("Prev"), self._move_prev)
      self.register_button(
        ButtonNode(f"{self._ui_state.current_page_index + 1}/{self.total_pages}"),
        self._move_next,
      )
      self.register_button(ButtonNode("Next"), self._move_next)
      self.register_button(BreakButtonNode())

    self.register_button(
      ButtonNode("Health"),
      self._open_health_page,
    )

    self.register_button(
      ButtonNode("IPs & MACs"),
      self._open_ips_page,
    )

    self.register_button(
      ButtonNode("Created"),
      self._open_created_page,
    )

    self.register_button(BreakButtonNode())
    self.register_button(CancelButtonNode(), self._handle_cancel)

  async def _open_health_page(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(DockerPageType.health)

  async def _open_ips_page(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(DockerPageType.ips)

  async def _open_created_page(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(DockerPageType.created)

  async def _move_next(self, navigator: TelebotPageNavigator) -> None:
    self._ui_state.current_page_index = (self._ui_state.current_page_index + 1) % self.total_pages
    self._clamp_page_index()
    self._texts = self.build_telegram_table()
    await navigator.update()

  async def _move_prev(self, navigator: TelebotPageNavigator) -> None:
    self._ui_state.current_page_index = (self._ui_state.current_page_index - 1) % self.total_pages
    self._clamp_page_index()
    self._texts = self.build_telegram_table()
    await navigator.update()

  async def _handle_cancel(self, navigator: TelebotPageNavigator) -> None:
    await navigator.stop()

  def _clamp_page_index(self) -> None:
    if self._ui_state.current_page_index >= self.total_pages:
      self._ui_state.current_page_index = self.total_pages - 1
    elif self._ui_state.current_page_index < 0:
      self._ui_state.current_page_index = 0

  async def _reload_rows(self) -> None:
    containers = await self._containers_helper.get_containers()
    self._rows = self.get_rows(containers)
    self._clamp_page_index()

  @abstractmethod
  def get_rows(self, containers: List[DockerContainerDto]) -> List[RowDtoT]:
    pass

  @abstractmethod
  def build_telegram_table(self) -> List[telebot.types.InputRichBlock]:
    pass

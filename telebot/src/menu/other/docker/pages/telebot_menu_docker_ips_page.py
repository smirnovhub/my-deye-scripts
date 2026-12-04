import telebot

from enum import Enum
from typing import Any, List, Union, cast

from telebot_buttons import *
from button_style import ButtonStyle
from cell_align import CellAlign
from table_cell import TableCell
from docker_page_type import DockerPageType
from docker_ui_state import DockerUiState
from telebot_navigation_page import TelebotNavigationPage
from telebot_page_navigator import TelebotPageNavigator
from docker_containers_helper import DockerContainersHelper, PrintableContainerNetworkRowDto

class TelebotMenuDockerIPsPage(TelebotNavigationPage):
  def __init__(
    self,
    ui_state: DockerUiState,
  ):
    super().__init__()
    self._ui_state = ui_state
    self._texts: List[telebot.types.InputRichBlock] = []
    self._containers_helper = DockerContainersHelper(self._logger)
    self._rows: List[PrintableContainerNetworkRowDto] = []

  @property
  def _total_pages(self) -> int:
    if not self._rows:
      return 1
    return (len(self._rows) + self._ui_state.items_per_page - 1) // self._ui_state.items_per_page

  @property
  def page_type(self) -> Enum:
    return DockerPageType.ips

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return telebot.types.InputRichMessage(blocks = self._texts)

  async def on_navigate(
    self,
    navigator: TelebotPageNavigator,
    **kwargs: Any,
  ) -> None:
    await self._reload_rows()
    self._texts = self._build_telegram_table()

  async def on_auto_update(self, navigator: TelebotPageNavigator) -> None:
    await self._reload_rows()
    self._texts = self._build_telegram_table()
    await navigator.update()

  def create_buttons(self) -> None:
    if self._total_pages > 1:
      self.register_button(ButtonNode("Prev"), self._move_prev)
      self.register_button(
        ButtonNode(f"{self._ui_state.current_page_index + 1}/{self._total_pages}"),
        self._move_next,
      )
      self.register_button(ButtonNode("Next"), self._move_next)
      self.register_button(BreakButtonNode())

    self.register_button(
      ButtonNode("Health"),
      self._open_health_page,
    )

    self.register_button(ButtonNode(
      text = "IPs & MACs",
      style = ButtonStyle.success,
    ))

    self.register_button(
      ButtonNode("Created"),
      self._open_ports_page,
    )

    self.register_button(BreakButtonNode())
    self.register_button(CancelButtonNode(), self._handle_cancel)

  async def _open_health_page(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(DockerPageType.health)

  async def _open_ports_page(self, navigator: TelebotPageNavigator) -> None:
    await navigator.navigate(DockerPageType.created)

  async def _move_next(self, navigator: TelebotPageNavigator) -> None:
    self._ui_state.current_page_index = (self._ui_state.current_page_index + 1) % self._total_pages
    self._texts = self._build_telegram_table()
    await navigator.update()

  async def _move_prev(self, navigator: TelebotPageNavigator) -> None:
    self._ui_state.current_page_index = (self._ui_state.current_page_index - 1) % self._total_pages
    self._texts = self._build_telegram_table()
    await navigator.update()

  async def _handle_cancel(self, navigator: TelebotPageNavigator) -> None:
    await navigator.stop()

  async def _reload_rows(self) -> None:
    containers = await self._containers_helper.get_containers()
    self._rows = self._containers_helper.get_printable_network_rows(containers)
    self._clamp_page_index()

  def _clamp_page_index(self) -> None:
    if self._ui_state.current_page_index >= self._total_pages:
      self._ui_state.current_page_index = self._total_pages - 1
    elif self._ui_state.current_page_index < 0:
      self._ui_state.current_page_index = 0

  def _get_footer(self) -> str:
    return f"Containers count: {len(self._rows)}"

  @staticmethod
  def _normalize_addr_list(addresses: List[str]) -> List[str]:
    if not addresses:
      return ["-"]
    # Keep index alignment even if a specific entry is blank
    items = [addr.strip() if addr.strip() else "-" for addr in addresses]
    return items or ["-"]

  def _build_telegram_table(self) -> List[telebot.types.InputRichBlock]:
    self._clamp_page_index()

    start = self._ui_state.current_page_index * self._ui_state.items_per_page
    end = start + self._ui_state.items_per_page
    page_rows = self._rows[start:end]

    header = ("#", "Container", "IP", "MAC")
    rows_data: List[List[TableCell]] = [[
      TableCell(
        value = col_title,
        is_header = True,
        is_bold = True,
        align = CellAlign.center,
      ) for col_title in header
    ]]

    for row in page_rows:
      ip_list = self._normalize_addr_list(row.ips)
      mac_list = self._normalize_addr_list(row.macs)
      span = max(len(ip_list), len(mac_list), 1)

      # Pad lists to equal length so index i keeps IP and MAC aligned row by row
      aligned_ips = ip_list + ["-"] * (span - len(ip_list))
      aligned_macs = mac_list + ["-"] * (span - len(mac_list))

      for sub_idx in range(span):
        line_cells: List[TableCell] = []

        if sub_idx == 0:
          line_cells.append(TableCell(
            value = row.indicator,
            rowspan = span,
            align = CellAlign.center,
          ))
          line_cells.append(TableCell(
            value = row.name,
            rowspan = span,
            align = CellAlign.left,
          ))

        line_cells.append(TableCell(
          value = aligned_ips[sub_idx],
          align = CellAlign.right,
        ))
        line_cells.append(TableCell(
          value = aligned_macs[sub_idx],
          align = CellAlign.right,
        ))

        rows_data.append(line_cells)

    cells = TableCell.create_cells(rows_data)

    return [
      telebot.types.InputRichBlockParagraph(
        telebot.types.RichTextBold(cast(
          telebot.types.RichText,
          "Docker containers IPs and MACs:",
        ))),
      telebot.types.InputRichBlockTable(
        cells = cells,
        is_bordered = True,
        is_striped = False,
        is_compact = True,
      ),
      telebot.types.InputRichBlockFooter(cast(
        telebot.types.RichText,
        self._get_footer(),
      )),
    ]

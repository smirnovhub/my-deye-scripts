import telebot

from enum import Enum
from typing import List, cast

from telebot_buttons import *
from cell_align import CellAlign
from table_cell import TableCell
from docker_ui_state import DockerUiState
from docker_page_type import DockerPageType
from telebot_menu_docker_base_page import TelebotMenuDockerBasePage
from docker_containers_helper import PrintableContainerCreatedRowDto

class TelebotMenuDockerCreatedPage(TelebotMenuDockerBasePage):
  def __init__(
    self,
    ui_state: DockerUiState,
  ):
    super().__init__(ui_state)
    self._rows: List[PrintableContainerCreatedRowDto] = []

  @property
  def total_pages(self) -> int:
    if not self._rows:
      return 1
    return (len(self._rows) + self._ui_state.items_per_page - 1) // self._ui_state.items_per_page

  @property
  def page_type(self) -> Enum:
    return DockerPageType.created

  async def reload_rows(self) -> None:
    containers = await self._containers_helper.get_containers()
    self._rows = self._containers_helper.get_printable_created_rows(containers)
    self.clamp_page_index()

  def _get_footer(self) -> str:
    return f"Containers count: {len(self._rows)}"

  def _build_telegram_table(self) -> List[telebot.types.InputRichBlock]:
    self.clamp_page_index()

    start = self._ui_state.current_page_index * self._ui_state.items_per_page
    end = start + self._ui_state.items_per_page
    page_rows = self._rows[start:end]

    header = ("#", "Container", "Created")
    # Match row tuple length to the 3-column header
    rows = [header] + [(row.indicator, row.name, row.created) for row in page_rows]

    rows_data = [[
      TableCell(
        value = value,
        is_header = row_idx == 0,
        is_bold = row_idx == 0,
        align = CellAlign.center if row_idx == 0 or col_idx == 0 else
        (CellAlign.left if col_idx == 1 else CellAlign.right),
      ) for col_idx, value in enumerate(row_data)
    ] for row_idx, row_data in enumerate(rows)]

    cells = TableCell.create_cells(rows_data)

    return [
      telebot.types.InputRichBlockParagraph(
        telebot.types.RichTextBold(cast(
          telebot.types.RichText,
          "Docker containers creation dates:",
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

import telebot

from enum import Enum
from typing import List, cast

from common.utils.app_logger import AppLogger
from deye_telebot.src.menu.other.docker.docker_container_dto import DockerContainerDto
from deye_telebot.src.menu.other.docker.docker_containers_helper import PrintableContainerHealthRowDto
from deye_telebot.src.menu.other.docker.docker_ui_state import DockerUiState
from deye_telebot.src.menu.other.docker.pages.docker_page_type import DockerPageType
from deye_telebot.src.menu.other.docker.pages.telebot_menu_docker_base_page import TelebotMenuDockerBasePage
from deye_telebot.src.rich_messages.cell_align import CellAlign
from deye_telebot.src.rich_messages.table_cell import TableCell

class TelebotMenuDockerHealthPage(TelebotMenuDockerBasePage[PrintableContainerHealthRowDto]):
  def __init__(
    self,
    logger: AppLogger,
    ui_state: DockerUiState,
  ) -> None:
    super().__init__(
      logger = logger,
      ui_state = ui_state,
    )

  @property
  def page_type(self) -> Enum:
    return DockerPageType.health

  def get_rows(self, containers: List[DockerContainerDto]) -> List[PrintableContainerHealthRowDto]:
    return self._containers_helper.get_printable_health_rows(containers)

  def build_telegram_table(self) -> List[telebot.types.InputRichBlock]:
    start = self._ui_state.current_page_index * self._ui_state.items_per_page
    end = start + self._ui_state.items_per_page
    page_rows = self._rows[start:end]

    header = ("#", "Container", "State", "Uptime")
    rows = [header] + [(row.indicator, row.name, row.state, row.status) for row in page_rows]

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
          "Docker containers health:",
        ))),
      telebot.types.InputRichBlockTable(
        cells = cells,
        is_bordered = True,
        is_striped = False,
        is_compact = True,
      ),
      telebot.types.InputRichBlockFooter(cast(
        telebot.types.RichText,
        f"Containers count: {len(self._rows)}",
      )),
    ]

import telebot

from enum import Enum
from typing import List, cast

from common.utils.app_logger import AppLogger
from deye_telebot.src.menu.other.docker.docker_container_dto import DockerContainerDto
from deye_telebot.src.menu.other.docker.docker_containers_helper import PrintableContainerNetworkRowDto
from deye_telebot.src.menu.other.docker.docker_ui_state import DockerUiState
from deye_telebot.src.menu.other.docker.pages.docker_page_type import DockerPageType
from deye_telebot.src.menu.other.docker.pages.telebot_menu_docker_base_page import TelebotMenuDockerBasePage
from deye_telebot.src.rich_messages.cell_align import CellAlign
from deye_telebot.src.rich_messages.table_cell import TableCell

class TelebotMenuDockerIPsPage(TelebotMenuDockerBasePage[PrintableContainerNetworkRowDto]):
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
    return DockerPageType.ips

  def get_rows(self, containers: List[DockerContainerDto]) -> List[PrintableContainerNetworkRowDto]:
    return self._containers_helper.get_printable_network_rows(containers)

  @staticmethod
  def _normalize_addr_list(addresses: List[str]) -> List[str]:
    if not addresses:
      return ["-"]

    # Keep index alignment even if a specific entry is blank
    items = [addr.strip() if addr.strip() else "-" for addr in addresses]
    return items or ["-"]

  def build_telegram_table(self) -> List[telebot.types.InputRichBlock]:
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
        f"Containers count: {len(self._rows)}",
      )),
    ]

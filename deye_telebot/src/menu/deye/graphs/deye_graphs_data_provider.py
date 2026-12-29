import aiohttp

from typing import List, Optional
from datetime import date
from email.message import Message
from urllib.parse import urljoin, unquote
from http import HTTPStatus
from io import BytesIO

from common.graphs.deye_graph_inverter_data import DeyeGraphInverterData
from common.graphs.deye_graph_inverters import DeyeGraphInverters
from common.utils.env_utils import EnvUtils
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync
from deye_telebot.src.telebot_utils import TelebotUtils

class DeyeGraphsDataProvider:
  def __init__(self) -> None:
    self._server_url = EnvUtils.get_remote_graph_server_url()
    self._dates: List[date] = []
    self._inverters: List[DeyeGraphInverterData] = []
    self._selected_date: Optional[date] = None
    self._selected_inverter: Optional[str] = None
    self._selected_group: Optional[str] = None
    self._selected_graph_name: Optional[str] = None

  @property
  def dates(self) -> List[date]:
    # Return the currently available dates
    return self._dates

  @property
  def inverters(self) -> List[DeyeGraphInverterData]:
    # Return the currently available inverters
    return self._inverters

  @property
  def selected_date(self) -> date:
    # Return the currently selected date
    if not self._selected_date:
      raise RuntimeError("Date is not selected")
    return self._selected_date

  def set_selected_date(self, value: date) -> None:
    # Update the selected date value
    self._selected_date = value

  @property
  def selected_inverter(self) -> str:
    # Return the currently selected inverter name
    if not self._selected_inverter:
      raise RuntimeError("Inverter is not selected")
    return self._selected_inverter

  @property
  def selected_group(self) -> str:
    # Return the currently selected group name
    if not self._selected_group:
      raise RuntimeError("Group is not selected")
    return self._selected_group

  def set_selected_inverter(self, value: str) -> None:
    # Update the selected inverter value
    self._selected_inverter = value

  def set_selected_group(self, value: str) -> None:
    # Update the selected group value
    self._selected_group = value

  @property
  def selected_graph_name(self) -> str:
    # Return the name of the selected graph
    if not self._selected_graph_name:
      raise RuntimeError("Graph name is not selected")
    return self._selected_graph_name

  def set_selected_graph_name(self, value: str) -> None:
    # Update the selected graph name value
    self._selected_graph_name = value

  async def check_graph_server_available(self) -> None:
    session = await HttpSessionSingletonAsync.get_session()
    ping_endpoint = urljoin(self._server_url, "/ping")
    async with session.get(ping_endpoint) as response:
      # Read the entire response body to allow aiohttp to reuse the connection (Keep-Alive)
      await response.read()
      response.raise_for_status()

  async def load_graph_dates(self) -> List[date]:
    url = urljoin(self._server_url, "/graphs")
    session = await HttpSessionSingletonAsync.get_session()
    async with session.get(url) as response:
      if response.status != HTTPStatus.OK:
        text = await response.text()
        raise RuntimeError(TelebotUtils.get_response_message(text))

      # Check if the response body is valid JSON
      data = await response.json()

    if not isinstance(data, dict):
      raise TypeError(f"Graphs server {self._server_url} returned wrong json type")

    if "dates" not in data:
      raise RuntimeError("No field 'dates' in graphs server response")

    self._dates = sorted([date.fromisoformat(d) for d in data["dates"]], reverse = True)
    return self._dates

  async def load_graph_inverters(self, graph_date: date) -> List[DeyeGraphInverterData]:
    url = urljoin(self._server_url, f"/graphs/{graph_date.isoformat()}")
    session = await HttpSessionSingletonAsync.get_session()
    async with session.get(url) as response:
      text = await response.text()
      if response.status != HTTPStatus.OK:
        raise RuntimeError(TelebotUtils.get_response_message(text))

      self._inverters = DeyeGraphInverters.from_json(text).inverters
      return self._inverters

  async def get_graph_image(
    self,
    graph_date: date,
    inverter: str,
    graph_name: str,
  ) -> BytesIO:
    format = EnvUtils.get_deye_graphs_format()
    url = urljoin(self._server_url, f"/graphs/{format}/{graph_date.isoformat()}/{inverter}/{graph_name}")
    session = await HttpSessionSingletonAsync.get_session()
    async with session.get(url) as response:
      if response.status != HTTPStatus.OK:
        text = await response.text()
        raise RuntimeError(TelebotUtils.get_response_message(text))

      content = await response.read()
      file = BytesIO(content)

    file.name = f"deye-{graph_date}-{inverter}-{graph_name}.{format}"
    return file

  async def get_graph_data(
    self,
    graph_date: date,
    format: str,
  ) -> BytesIO:
    url = urljoin(self._server_url, f"/graphs/{format}/{graph_date.isoformat()}")
    session = await HttpSessionSingletonAsync.get_session()
    timeout = aiohttp.ClientTimeout(total = 300)
    async with session.get(url, timeout = timeout) as response:
      if response.status != HTTPStatus.OK:
        text = await response.text()
        raise RuntimeError(TelebotUtils.get_response_message(text))

      content = await response.read()
      content_disposition = response.headers.get("Content-Disposition", "")

    filename = f"deye.{format}"

    if content_disposition:
      msg = Message()
      msg["Content-Disposition"] = content_disposition

      # RFC 6266: filename* has a high priprity
      filename_ext = msg.get_param("filename*", header = "Content-Disposition")

      if filename_ext:
        if isinstance(filename_ext, tuple):
          charset, _, value = filename_ext
          filename = unquote(value, encoding = charset or "utf-8", errors = "replace")
        else:
          filename = unquote(filename_ext)
      else:
        filename_simple = msg.get_param("filename", header = "Content-Disposition")
        if filename_simple:
          if isinstance(filename_simple, str):
            filename = filename_simple

    file = BytesIO(content)
    file.name = filename

    return file

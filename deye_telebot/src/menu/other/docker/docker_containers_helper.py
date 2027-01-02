import json
import re

from dataclasses import dataclass
from datetime import datetime, timedelta
from http import HTTPStatus
from typing import List, Optional
from urllib.parse import urljoin

from common.utils.app_logger import AppLogger
from common.utils.common_utils import CommonUtils
from common.utils.env_utils import EnvUtils
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync
from deye.src.utils.deye_utils import DeyeUtils
from deye_telebot.src.menu.other.docker.docker_container_dto import DockerContainerDto

@dataclass
class PrintableContainerHealthRowDto:
  index: int
  indicator: str
  name: str
  state: str
  status: str

@dataclass
class PrintableContainerNetworkRowDto:
  index: int
  indicator: str
  name: str
  ips: List[str]
  macs: List[str]

@dataclass
class PrintableContainerCreatedRowDto:
  index: int
  indicator: str
  name: str
  created: str

class DockerContainersHelper:
  _HEALTH_SUFFIX_RE = re.compile(r"\s*\([^)]*\)\s*$")
  _UP_PREFIX_RE = re.compile(r"^up\s+", re.IGNORECASE)
  _LESS_THAN_SECOND_RE = re.compile(r"\bless\s+than\s+a\s+second\b", re.IGNORECASE)
  _ABOUT_MINUTE_RE = re.compile(r"\babout\s+a\s+minute\b", re.IGNORECASE)
  _ABOUT_HOUR_RE = re.compile(r"\babout\s+an\s+hour\b", re.IGNORECASE)
  _UNIT_VALUE_RE = re.compile(
    r"\b(?P<value>\d+)\s+(?P<unit>seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b",
    re.IGNORECASE,
  )

  def __init__(self, logger: AppLogger) -> None:
    self._logger = logger

  async def get_containers(self) -> List[DockerContainerDto]:
    session = await HttpSessionSingletonAsync.get_session()
    proxy_url = EnvUtils.get_docker_proxy_url()
    url = urljoin(proxy_url, "/containers/json?all=1")

    async with session.get(url) as response:
      # Read response body first to ensure it is always consumed
      payload = await response.text()

      if response.status != HTTPStatus.OK:
        err_str = f"Failed to fetch containers from {url}, status code: {response.status}"
        self._logger.error(err_str)
        raise ValueError(err_str)

      if not payload.strip():
        err_str = f"Empty response body while fetching containers from {url}"
        self._logger.error(err_str)
        raise ValueError(err_str)

      raw_items = json.loads(payload)
      containers = [DockerContainerDto.from_dict(item) for item in raw_items]
      return self.get_filtered_containers(containers)

  @staticmethod
  def get_status_emoji(container: DockerContainerDto) -> str:
    state = container.State.lower()
    health = container.health.lower()

    if health == "unhealthy" or state in ("exited", "dead"):
      return CommonUtils.large_red_circle_emoji

    if health == "starting" or state in ("restarting", "paused", "created"):
      return CommonUtils.large_yellow_circle_emoji

    if state == "running":
      return CommonUtils.large_green_circle_emoji

    return CommonUtils.large_yellow_circle_emoji

  @classmethod
  def parse_human_duration(cls, text: Optional[str]) -> Optional[timedelta]:
    if not text:
      return None

    # Remove trailing health suffix and leading/trailing whitespace
    cleaned = cls._HEALTH_SUFFIX_RE.sub("", text).strip()
    if not cleaned:
      return None

    # Parse duration only when status starts with "Up"
    if not cls._UP_PREFIX_RE.match(cleaned):
      return None

    duration_part = cls._UP_PREFIX_RE.sub("", cleaned, count = 1).strip()
    if not duration_part:
      return None

    if cls._LESS_THAN_SECOND_RE.search(duration_part):
      return timedelta(0)

    if cls._ABOUT_MINUTE_RE.search(duration_part):
      return timedelta(minutes = 1)

    if cls._ABOUT_HOUR_RE.search(duration_part):
      return timedelta(hours = 1)

    match = cls._UNIT_VALUE_RE.search(duration_part)
    if not match:
      return None

    value = int(match.group("value"))
    unit = match.group("unit").lower().rstrip("s")

    # Match Docker HumanDuration approximation rules for months and years
    if unit == "second":
      return timedelta(seconds = value)
    if unit == "minute":
      return timedelta(minutes = value)
    if unit == "hour":
      return timedelta(hours = value)
    if unit == "day":
      return timedelta(days = value)
    if unit == "week":
      return timedelta(weeks = value)
    if unit == "month":
      return timedelta(days = value * 30)
    if unit == "year":
      return timedelta(days = value * 365)

    return None

  @classmethod
  def _status_priority(cls, container: DockerContainerDto) -> int:
    state = (container.State or "").strip().lower()
    health = (container.health or "").strip().lower()

    # Map red (problem/stopped), yellow (transitional/starting), and green (healthy/running) states
    if state in {"exited", "dead", "created"} or health == "unhealthy":
      return 0
    if state in {"restarting", "paused"} or health == "starting":
      return 1
    if state == "running":
      return 2
    return 3

  @classmethod
  def _get_sorted_containers(cls, containers: List[DockerContainerDto]) -> List[DockerContainerDto]:
    return sorted(
      containers,
      key = lambda c: (
        cls._status_priority(c),
        (c.name or "").lower(),
        (c.Id or "").lower(),
      ),
    )

  def get_filtered_containers(self, containers: List[DockerContainerDto]) -> List[DockerContainerDto]:
    excluded_names = {
      "init-permissions",
    }

    return [container for container in containers if container.name not in excluded_names]

  def get_printable_health_rows(self, containers: List[DockerContainerDto]) -> List[PrintableContainerHealthRowDto]:
    sorted_containers = self._get_sorted_containers(containers)
    rows: List[PrintableContainerHealthRowDto] = []

    for idx, container in enumerate(sorted_containers, start = 1):
      indicator = self.get_status_emoji(container)
      state_label = container.health if container.health else container.State
      duration = self.parse_human_duration(container.Status)
      status_label = DeyeUtils.format_timedelta(duration, add_seconds = duration < timedelta(
        minutes = 1)) if duration is not None else "-"

      rows.append(
        PrintableContainerHealthRowDto(
          index = idx,
          indicator = indicator,
          name = container.name,
          state = state_label,
          status = status_label,
        ))

    return rows

  @staticmethod
  def _parse_created_at(container: DockerContainerDto) -> datetime:
    if container.Created and container.Created > 0:
      # Return naive datetime from Unix timestamp
      return datetime.fromtimestamp(container.Created)
    return datetime.min

  def get_printable_created_rows(self, containers: List[DockerContainerDto]) -> List[PrintableContainerCreatedRowDto]:
    sorted_containers = self._get_sorted_containers(containers)
    rows: List[PrintableContainerCreatedRowDto] = []

    for idx, c in enumerate(sorted_containers, start = 1):
      indicator = self.get_status_emoji(c)
      created_dt = self._parse_created_at(c)
      rows.append(
        PrintableContainerCreatedRowDto(
          index = idx,
          indicator = indicator,
          name = c.name,
          created = created_dt.strftime("%Y-%m-%d"),
        ))

    return rows

  def get_printable_network_rows(self, containers: List[DockerContainerDto]) -> List[PrintableContainerNetworkRowDto]:
    sorted_containers = self._get_sorted_containers(containers)
    rows: List[PrintableContainerNetworkRowDto] = []

    for idx, c in enumerate(sorted_containers, start = 1):
      indicator = self.get_status_emoji(c)
      ips_list, macs_list = self._extract_paired_addresses(c)
      rows.append(
        PrintableContainerNetworkRowDto(
          index = idx,
          indicator = indicator,
          name = c.name,
          ips = ips_list,
          macs = macs_list,
        ))

    return rows

  @staticmethod
  def _extract_paired_addresses(container: DockerContainerDto) -> tuple[List[str], List[str]]:
    pairs: List[tuple[str, str]] = []
    raw_networks = getattr(container, "Networks", None)

    if isinstance(raw_networks, dict):
      # Sort by network name for deterministic pairing across refreshes
      for net_name in sorted(raw_networks.keys()):
        net_info = raw_networks.get(net_name)
        if not isinstance(net_info, dict):
          continue
        ip = (net_info.get("IPAddress") or "").strip()
        mac = (net_info.get("MacAddress") or "").strip()
        if ip or mac:
          pairs.append((ip or "-", mac or "-"))

    if pairs:
      ips = [ip for ip, _ in pairs]
      macs = [mac for _, mac in pairs]
      return ips, macs

    # Fallback when only flat lists are available on DTO
    fallback_ips = list(container.ip_addresses) if container.ip_addresses else []
    fallback_macs = list(container.mac_addresses) if container.mac_addresses else []
    max_len = max(len(fallback_ips), len(fallback_macs))

    if max_len == 0:
      return ["-"], ["-"]

    synced_ips = [fallback_ips[i] if i < len(fallback_ips) and fallback_ips[i] else "-" for i in range(max_len)]
    synced_macs = [fallback_macs[i] if i < len(fallback_macs) and fallback_macs[i] else "-" for i in range(max_len)]
    return synced_ips, synced_macs

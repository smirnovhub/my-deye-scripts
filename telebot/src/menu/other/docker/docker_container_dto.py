from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple
from mashumaro.mixins.json import DataClassJSONMixin

@dataclass
class DockerContainerDto(DataClassJSONMixin):
  Id: str
  Names: List[str]
  State: str
  Status: str
  Created: int = 0
  NetworkSettings: Dict[str, Any] = field(default_factory = dict)

  @property
  def name(self) -> str:
    if self.Names:
      return self.Names[0].lstrip("/")
    return self.Id[:12]

  @property
  def health(self) -> str:
    lower_status = self.Status.lower()
    if "health: starting" in lower_status:
      return "starting"
    if "unhealthy" in lower_status:
      return "unhealthy"
    if "healthy" in lower_status:
      return "healthy"
    return ""

  @property
  def _ip_mac_pairs(self) -> List[Tuple[str, str]]:
    networks = self.NetworkSettings.get("Networks")
    if not isinstance(networks, dict):
      return []

    pairs: List[Tuple[str, str]] = []
    seen: set[Tuple[str, str]] = set()

    for net_cfg in networks.values():
      if not isinstance(net_cfg, dict):
        continue

      mac = (net_cfg.get("MacAddress") or "").strip().lower() or "-"

      for key in ("IPAddress", "GlobalIPv6Address"):
        ip = (net_cfg.get(key) or "").strip()
        if ip:
          pair = (ip, mac)
          if pair not in seen:
            seen.add(pair)
            pairs.append(pair)

    return pairs

  @property
  def ip_addresses(self) -> List[str]:
    return [ip for ip, _ in self._ip_mac_pairs]

  @property
  def mac_addresses(self) -> List[str]:
    return [mac for _, mac in self._ip_mac_pairs]

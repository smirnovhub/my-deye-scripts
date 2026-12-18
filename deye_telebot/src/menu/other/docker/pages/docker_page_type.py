from enum import Enum, auto

class DockerPageType(Enum):
  health = auto()
  ips = auto()
  created = auto()

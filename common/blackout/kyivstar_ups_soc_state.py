from dataclasses import dataclass
from mashumaro.mixins.json import DataClassJSONMixin

@dataclass
class KyivstarUpsSocState(DataClassJSONMixin):
  charge_percent: float = -1
  charging_state: str = "unknown"

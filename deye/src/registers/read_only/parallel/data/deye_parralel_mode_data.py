import json

from enum import Enum
from typing import Any
from dataclasses import dataclass, asdict

from deye.src.registers.enum.deye_parallel_mode import DeyeParallelMode
from deye.src.registers.enum.deye_parallel_mode_phase import DeyeParallelModePhase

@dataclass
class DeyeParallelModeData:
  enabled: bool
  mode: DeyeParallelMode
  phase: DeyeParallelModePhase
  modbus_sn: int

  class EnumEncoder(json.JSONEncoder):
    def default(self, o: Any) -> Any:
      if isinstance(o, Enum):
        return o.name
      return super().default(o)

  def __str__(self) -> str:
    # Compact JSON in a single line
    return json.dumps(
      asdict(self),
      ensure_ascii = False,
      cls = self.EnumEncoder,
    )

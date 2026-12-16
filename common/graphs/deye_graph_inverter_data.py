from typing import List
from dataclasses import dataclass
from mashumaro.mixins.json import DataClassJSONMixin

from common.graphs.deye_graph_group_data import DeyeGraphGroupData

@dataclass
class DeyeGraphInverterData(DataClassJSONMixin):
  inverter: str
  groups: List[DeyeGraphGroupData]

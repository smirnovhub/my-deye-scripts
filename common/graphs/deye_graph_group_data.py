from typing import List
from dataclasses import dataclass
from mashumaro.mixins.json import DataClassJSONMixin

from common.graphs.deye_graph_data import DeyeGraphData

@dataclass
class DeyeGraphGroupData(DataClassJSONMixin):
  group: str
  graphs: List[DeyeGraphData]

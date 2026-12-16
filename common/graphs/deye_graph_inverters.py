from typing import List
from datetime import date
from dataclasses import dataclass
from mashumaro.mixins.json import DataClassJSONMixin

from common.graphs.deye_graph_inverter_data import DeyeGraphInverterData

@dataclass
class DeyeGraphInverters(DataClassJSONMixin):
  graph_date: date
  inverters: List[DeyeGraphInverterData]

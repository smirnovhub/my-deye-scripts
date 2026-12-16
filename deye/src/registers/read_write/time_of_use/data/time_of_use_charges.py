from typing import List

from dataclasses import dataclass

from deye.src.registers.read_write.time_of_use.data.time_of_use_charge import TimeOfUseCharge

@dataclass
class TimeOfUseCharges:
  values: List[TimeOfUseCharge]

  def check_bounds(self, items_count: int) -> None:
    if self.values and len(self.values) != items_count:
      raise ValueError(f'charges count should be {items_count}')

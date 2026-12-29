from typing import List
from functools import cached_property

from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.deye_registers import DeyeRegisters

class TotalStatRegisters(DeyeRegisters):
  def __init__(self, prefix: str = "") -> None:
    super().__init__(prefix)

  @cached_property
  def all_registers(self) -> List[DeyeRegister]:
    return [
      self.total_pv_production_register,
      self.total_gen_energy_register,
      self.total_load_consumption_register,
      self.total_grid_purchased_energy_register,
      self.total_grid_feed_in_energy_register,
      self.total_battery_charged_energy_register,
      self.total_battery_discharged_energy_register,
      self.total_pv_production_cost_register,
      self.total_grid_purchased_energy_cost_register,
      self.total_gen_energy_cost_register,
    ]

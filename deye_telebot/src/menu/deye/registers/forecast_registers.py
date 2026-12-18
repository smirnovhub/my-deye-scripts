from typing import List
from functools import cached_property

from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.deye_register import DeyeRegister

class ForecastRegisters(DeyeRegisters):
  def __init__(self, prefix: str = ''):
    super().__init__(prefix)

  @cached_property
  def all_registers(self) -> List[DeyeRegister]:
    return [
      self.battery_soc_register,
      self.battery_capacity_register,
      self.battery_current_register,
      self.battery_power_register,
    ]

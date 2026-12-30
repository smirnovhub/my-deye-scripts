from typing import Any, Dict

from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.registers.read_only.cost.base_energy_cost_register import BaseEnergyCostRegister
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor

class TodayEnergyCostRegister(BaseEnergyCostRegister):
  def __init__(
    self,
    energy_register: DeyeRegister,
    energy_costs: Dict[int, float],
    description: str,
    suffix: str,
    group: DeyeRegisterGroup,
    avg: DeyeRegisterAverageType = DeyeRegisterAverageType.none,
  ) -> None:
    super().__init__(
      energy_register = energy_register,
      energy_costs = energy_costs,
      description = description,
      suffix = suffix,
      group = group,
      avg = avg,
    )

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    energy = self._energy_register.value
    return round(energy * self.current_energy_cost, 2)

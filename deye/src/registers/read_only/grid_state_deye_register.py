from typing import Any, List

from deye.src.registers.enum.deye_grid_state import DeyeGridState
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.registers.read_only.int_deye_register import IntDeyeRegister
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor

class GridStateDeyeRegister(IntDeyeRegister):
  def __init__(
    self,
    address: int,
    description: str,
    suffix: str,
    group: DeyeRegisterGroup,
    avg: DeyeRegisterAverageType = DeyeRegisterAverageType.none,
  ) -> None:
    super().__init__(
      address = address,
      description = description,
      suffix = suffix,
      group = group,
      avg = avg,
    )
    self._value = DeyeGridState.unknown

  def read(self, interactors: List[DeyeModbusInteractor]) -> None:
    if len(interactors) == 1:
      self._value = self.read_internal(interactors[0])
      return

    self._value = DeyeGridState.on_grid
    for interactor in interactors:
      value = self.read_internal(interactor)
      if value != DeyeGridState.on_grid:
        self._value = DeyeGridState.off_grid
        break

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    value = super().read_internal(interactor)
    for state in DeyeGridState:
      if value == state.value:
        return state
    return DeyeGridState.unknown

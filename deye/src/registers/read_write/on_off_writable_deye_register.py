from typing import Any

from deye.src.registers.enum.deye_on_off_state import DeyeOnOffState
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.registers.read_only.int_deye_register import IntDeyeRegister
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor

class OnOffWritableDeyeRegister(IntDeyeRegister):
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
    self._value = DeyeOnOffState.unknown

  @property
  def can_write(self) -> bool:
    return True

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    value = super().read_internal(interactor)
    for mode in DeyeOnOffState:
      if value == mode.value:
        return mode
    return DeyeOnOffState.unknown

  def write(self, interactor: DeyeModbusInteractor, value: Any) -> None:
    if not isinstance(value, DeyeOnOffState):
      self.error(f"write(): value should be of type {DeyeOnOffState.__name__}")

    if value == DeyeOnOffState.unknown:
      self.error(f"write(): incorrect value of {DeyeOnOffState.__name__}, "
                 f"should be one of: {value.allowed_names}")

    if value.value < 0:
      self.error(f"write(): value of {DeyeOnOffState.__name__} should be >= 0")

    interactor.write_register(self.address, [value.value])

    self._value = value

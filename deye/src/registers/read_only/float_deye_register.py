from typing import Any, Optional

from datetime import timedelta

from deye.src.registers.base_deye_register import BaseDeyeRegister
from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor

class FloatDeyeRegister(BaseDeyeRegister):
  def __init__(
    self,
    address: int,
    description: str,
    suffix: str,
    group: DeyeRegisterGroup,
    avg: DeyeRegisterAverageType = DeyeRegisterAverageType.none,
    caching_time: Optional[timedelta] = None,
    quantity: int = 1,
  ) -> None:
    super().__init__(
      address = address,
      quantity = quantity,
      description = description,
      suffix = suffix,
      group = group,
      avg = avg,
      caching_time = caching_time,
    )
    self._value = 0.0
    self._scale = 10

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    data = interactor.read_register(self.address, self.quantity)
    return data[0] / self.scale

  def with_scale(self, scale: int) -> DeyeRegister:
    self._scale = scale
    return self

  @property
  def scale(self) -> int:
    return self._scale

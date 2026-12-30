from typing import Any, Optional
from datetime import timedelta

from deye.src.registers.base_deye_register import BaseDeyeRegister
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor

class IntDeyeRegister(BaseDeyeRegister):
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
    self._value = 0

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    return interactor.read_register(self.address, self.quantity)[0]

from typing import Any, Optional

from datetime import timedelta

from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.registers.read_only.float_deye_register import FloatDeyeRegister
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor
from deye.src.utils.deye_utils import DeyeUtils

class LongFloatDeyeRegister(FloatDeyeRegister):
  def __init__(
    self,
    address: int,
    description: str,
    suffix: str,
    group: DeyeRegisterGroup,
    avg: DeyeRegisterAverageType = DeyeRegisterAverageType.none,
    caching_time: Optional[timedelta] = None,
    quantity: int = 2,
  ) -> None:
    super().__init__(
      address = address,
      description = description,
      suffix = suffix,
      group = group,
      avg = avg,
      caching_time = caching_time,
      quantity = quantity,
    )

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    data = interactor.read_register(self.address, self.quantity)
    return DeyeUtils.from_long_register_values(data, self.scale)

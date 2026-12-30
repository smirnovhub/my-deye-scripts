from typing import Any, List, Optional

from datetime import timedelta

from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.registers.read_only.long_float_deye_register import LongFloatDeyeRegister
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor
from deye.src.utils.deye_utils import DeyeUtils

class LongFloatSplittedDeyeRegister(LongFloatDeyeRegister):
  def __init__(
    self,
    address: int,
    split_offset: int,
    description: str,
    suffix: str,
    group: DeyeRegisterGroup,
    avg: DeyeRegisterAverageType = DeyeRegisterAverageType.none,
    caching_time: Optional[timedelta] = None,
  ) -> None:
    super().__init__(
      address = address,
      description = description,
      suffix = suffix,
      group = group,
      avg = avg,
      caching_time = caching_time,
      quantity = split_offset + 1,
    )
    self._split_offset = split_offset

  @property
  def addresses(self) -> List[int]:
    return [self.address, self.address + self._split_offset]

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    data = interactor.read_register(self.address, self.quantity)
    return DeyeUtils.from_long_register_values([data[0], data[self._split_offset]], self.scale)

  @property
  def split_offset(self) -> int:
    return self._split_offset

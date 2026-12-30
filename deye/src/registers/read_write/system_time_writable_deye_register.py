import re

from typing import Any, Optional

from datetime import datetime, timedelta

from deye.src.registers.base_deye_register import BaseDeyeRegister
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor
from deye.src.utils.deye_utils import DeyeUtils

class SystemTimeWritableDeyeRegister(BaseDeyeRegister):
  def __init__(
    self,
    address: int,
    description: str,
    suffix: str,
    group: DeyeRegisterGroup,
    avg: DeyeRegisterAverageType = DeyeRegisterAverageType.none,
    caching_time: Optional[timedelta] = None,
  ) -> None:
    super().__init__(
      address = address,
      quantity = 3,
      description = description,
      suffix = suffix,
      group = group,
      avg = avg,
      caching_time = caching_time,
    )
    self._value = datetime(1970, 1, 1)

  @property
  def can_write(self) -> bool:
    return True

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    data = interactor.read_register(self.address, self.quantity)
    year, month, day, hour, minute, second = DeyeUtils.to_unsigned_bytes(data)

    try:
      value = datetime(year + 2000, month, day, hour, minute, second)
    except ValueError:
      value = datetime(1970, 1, 1)

    return value

  def write(self, interactor: DeyeModbusInteractor, value: Any) -> None:
    val = str(value)

    if not re.match(r"^\d{4}\-\d{2}\-\d{2}\s\d{2}\:\d{2}\:\d{2}$", val):
      self.error("write(): value doesn't match date/time format")

    year, month, day, hour, minute, second = [int(x) for x in re.split(r"[\-\:\s]", val)]

    if year < 2000:
      self.error("write(): year should be >= 2000")

    try:
      date = datetime(year, month, day, hour, minute, second)
    except ValueError as e:
      self.error(f"write(): {e}")

    values = DeyeUtils.to_inv_time([year - 2000, month, day, hour, minute, second])

    interactor.write_register(self.address, values)

    self._value = date

  @property
  def caching_time(self) -> Optional[timedelta]:
    return self._caching_time

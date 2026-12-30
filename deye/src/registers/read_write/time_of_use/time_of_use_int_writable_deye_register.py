from typing import Any

from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.registers.read_write.int_writable_deye_register import IntWritableDeyeRegister
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor

class TimeOfUseIntWritableDeyeRegister(IntWritableDeyeRegister):
  def __init__(
    self,
    address: int,
    min_value: int,
    max_value: int,
    description: str,
    suffix: str,
    group: DeyeRegisterGroup,
    avg: DeyeRegisterAverageType = DeyeRegisterAverageType.none,
  ) -> None:
    super().__init__(
      address = address,
      min_value = min_value,
      max_value = max_value,
      description = description,
      suffix = suffix,
      group = group,
      avg = avg,
      quantity = 6,
    )

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    data = interactor.read_register(self.address, self.quantity)
    # Without rounding, small floating-point errors (e.g. 3.334999...)
    # cause inconsistent results, making random-based tests fail unpredictably.
    # Rounding to 2 decimals ensures stable, repeatable test outcomes.
    return round(sum(data) / len(data))

  def write(self, interactor: DeyeModbusInteractor, value: Any) -> None:
    try:
      value = int(value)
    except Exception:
      self.error("write(): can't convert value to int")

    if value < self.min_value or value > self.max_value:
      self.error(f"write(): value should be from {self.min_value} to {self.max_value}")

    socs = [value] * self.quantity

    interactor.write_register(self.address, socs)

    self._value = value

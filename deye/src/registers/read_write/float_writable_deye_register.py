from typing import Any

from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.registers.read_only.float_deye_register import FloatDeyeRegister
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor

class FloatWritableDeyeRegister(FloatDeyeRegister):
  def __init__(
    self,
    address: int,
    min_value: float,
    max_value: float,
    description: str,
    suffix: str,
    group: DeyeRegisterGroup,
    avg = DeyeRegisterAverageType.none,
  ):
    super().__init__(
      address = address,
      description = description,
      suffix = suffix,
      group = group,
      avg = avg,
    )
    self._min_value = min_value
    self._max_value = max_value

  @property
  def can_write(self) -> bool:
    return True

  def write(self, interactor: DeyeModbusInteractor, value: Any) -> None:
    try:
      value = float(value)
    except Exception as e:
      self.error("write(): can't convert value to float")

    if value < self.min_value or value > self.max_value:
      self.error(f'write(): value should be from {self.min_value} to {self.max_value}')

    value = int(round(value * self.scale))

    interactor.write_register(self.address, [value])

    self._value = value / self.scale

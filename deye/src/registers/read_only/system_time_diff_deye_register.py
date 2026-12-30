from typing import Any, List

from datetime import datetime

from common.exceptions.deye_exceptions import DeyeValueException
from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.registers.read_only.int_deye_register import IntDeyeRegister
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor
from deye.src.utils.deye_utils import DeyeUtils

class SystemTimeDiffDeyeRegister(IntDeyeRegister):
  def __init__(
    self,
    system_time_register: DeyeRegister,
    description: str,
    suffix: str,
    group: DeyeRegisterGroup,
    avg: DeyeRegisterAverageType = DeyeRegisterAverageType.none,
  ) -> None:
    super().__init__(
      address = 0,
      description = description,
      suffix = suffix,
      group = group,
      avg = avg,
      quantity = 0,
    )
    self._system_time_register = system_time_register

  @property
  def addresses(self) -> List[int]:
    return self._system_time_register.addresses

  def enqueue(self, interactor: DeyeModbusInteractor) -> None:
    self._system_time_register.enqueue(interactor)

  def read(self, interactors: List[DeyeModbusInteractor]) -> None:
    self._system_time_register.read(interactors)
    super().read(interactors)

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    value = self._system_time_register.read_internal(interactor)
    if not isinstance(value, datetime):
      raise DeyeValueException(f"{type(self).__name__}.read_internal(): system time value should by of type 'datetime'")
    return round((value - DeyeUtils.get_current_time()).total_seconds())

  @property
  def system_time_register(self) -> DeyeRegister:
    return self._system_time_register

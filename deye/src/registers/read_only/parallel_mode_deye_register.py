from typing import Any
from datetime import timedelta

from deye.src.registers.base_deye_register import BaseDeyeRegister
from deye.src.registers.enum.deye_parallel_mode import DeyeParallelMode
from deye.src.registers.enum.deye_parallel_mode_phase import DeyeParallelModePhase
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.enum.deye_register_group import DeyeRegisterGroup
from deye.src.registers.read_only.parallel.data.deye_parralel_mode_data import DeyeParallelModeData
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor

class ParallelModeDeyeRegister(BaseDeyeRegister):
  _phase_map = {
    0: DeyeParallelModePhase.a,
    1: DeyeParallelModePhase.b,
    2: DeyeParallelModePhase.c,
    3: DeyeParallelModePhase.unknown,
  }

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
      quantity = 1,
      description = description,
      suffix = suffix,
      group = group,
      avg = avg,
      caching_time = timedelta(seconds = 1),
    )

  def read_internal(self, interactor: DeyeModbusInteractor) -> Any:
    value = interactor.read_register(self.address, self.quantity)[0]

    enabled = bool(value & (1 << 0))
    master = bool(value & (1 << 1))
    phase = (value >> 8) & 0b11
    modbus_sn = (value >> 10) & 0b111111

    return DeyeParallelModeData(
      enabled = enabled,
      mode = DeyeParallelMode.master if master else DeyeParallelMode.slave,
      phase = self._phase_map[phase],
      modbus_sn = modbus_sn,
    )

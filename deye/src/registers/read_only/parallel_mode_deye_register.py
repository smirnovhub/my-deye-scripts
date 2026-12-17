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
  def __init__(
    self,
    address: int,
    description: str,
    suffix: str,
    group: DeyeRegisterGroup,
    avg = DeyeRegisterAverageType.none,
  ):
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
    is_master = bool(value & (1 << 1))
    mode = DeyeParallelMode.master if is_master else DeyeParallelMode.slave
    phase_code = (value >> 8) & 0b11
    modbus_sn = (value >> 10) & 0b111111

    phase_map = {
      0b00: DeyeParallelModePhase.a,
      0b01: DeyeParallelModePhase.b,
      0b10: DeyeParallelModePhase.c,
      0b11: DeyeParallelModePhase.unknown,
    }

    return DeyeParallelModeData(
      enabled = enabled,
      mode = mode,
      phase = phase_map[phase_code],
      modbus_sn = modbus_sn,
    )

from typing import List
from functools import cached_property

from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.deye_registers import DeyeRegisters

class DeyeCustomSingleRegisters(DeyeRegisters):
  def __init__(self, register: DeyeRegister, prefix: str = "") -> None:
    super().__init__(prefix)
    self._registers: List[DeyeRegister] = [register]

  @cached_property
  def all_registers(self) -> List[DeyeRegister]:
    return self._registers

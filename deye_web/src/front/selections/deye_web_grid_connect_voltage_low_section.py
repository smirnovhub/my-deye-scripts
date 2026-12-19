from typing import List

from deye_web.src.front.selections.deye_web_base_select_section import DeyeWebBaseSelectSection
from deye_web.src.deye_web_section import DeyeWebSection
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.deye_register import DeyeRegister

class DeyeWebGridConnectVoltageLowSection(DeyeWebBaseSelectSection):
  def __init__(self, registers: DeyeRegisters):
    super().__init__(DeyeWebSection.grid_connect_voltage_low)
    self._registers: List[DeyeRegister] = [
      registers.grid_connect_voltage_low_register,
    ]

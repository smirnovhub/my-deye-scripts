from typing import List

from deye_web.src.front.selections.deye_web_base_select_section import DeyeWebBaseSelectSection
from deye_web.src.deye_web_section import DeyeWebSection
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.deye_register import DeyeRegister

class DeyeWebTimeOfUsePowerSection(DeyeWebBaseSelectSection):
  def __init__(self, registers: DeyeRegisters):
    super().__init__(DeyeWebSection.time_of_use_power)
    self._registers: List[DeyeRegister] = [
      registers.time_of_use_power_register,
    ]

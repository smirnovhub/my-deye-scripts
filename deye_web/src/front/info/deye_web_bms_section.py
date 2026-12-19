from typing import List

from deye_web.src.front.info.deye_web_base_info_section import DeyeWebBaseInfoSection
from deye_web.src.deye_web_section import DeyeWebSection
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.deye_register import DeyeRegister

class DeyeWebBmsSection(DeyeWebBaseInfoSection):
  def __init__(self, registers: DeyeRegisters):
    super().__init__(
      DeyeWebSection.bms,
      only_master = True,
    )
    self._registers: List[DeyeRegister] = [
      registers.battery_soh_register,
      registers.battery_bms_charge_current_limit_register,
      registers.battery_bms_discharge_current_limit_register,
    ]

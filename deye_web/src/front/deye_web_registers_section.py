from typing import List

from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.registers.deye_register import DeyeRegister
from deye_web.src.deye_web_section import DeyeWebSection
from deye_web.src.front.deye_web_base_section import DeyeWebBaseSection

class DeyeWebRegistersSection(DeyeWebBaseSection):
  def __init__(self, section: DeyeWebSection, only_master: bool = False) -> None:
    super().__init__(section)
    self.loggers = DeyeLoggers()
    self.only_master: bool = only_master
    self._registers: List[DeyeRegister] = []

  @property
  def registers(self) -> List[DeyeRegister]:
    return self._registers

  def build_tab_content(self) -> str:
    return self.build_registers(self._registers)

  def build_registers(self, registers: List[DeyeRegister]) -> str:
    raise NotImplementedError("build_registers() is not implemented")

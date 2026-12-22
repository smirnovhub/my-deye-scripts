from typing import List
from abc import ABC, abstractmethod

from deye.src.registers.deye_registers import DeyeRegisters
from deye_web.src.front.selections.deye_web_base_select_section import DeyeWebBaseSelectSection
from deye_web.src.front.deye_web_registers_section import DeyeWebRegistersSection
from deye_web.src.front.deye_web_base_section import DeyeWebBaseSection
from deye_web.src.deye_web_constants import DeyeWebConstants
from deye_web.src.back.configs.deye_web_formatters_config import DeyeWebFormattersConfig
from common.utils.simple_singleton import singleton

@singleton
class DeyeWebSectionsHolderBase(ABC):
  def __init__(self):
    self._settings_menu_position = 4
    self._registers_sections: List[DeyeWebRegistersSection] = []
    self._writable_sections: List[DeyeWebRegistersSection] = []

    self._sections = self.build_sections(DeyeWebConstants.registers)

    for section in self._sections:
      if isinstance(section, DeyeWebRegistersSection):
        self._registers_sections.append(section)
      if isinstance(section, DeyeWebBaseSelectSection):
        self._writable_sections.append(section)

    # Use a set to automatically handle duplicates during collection
    unique_registers = set()

    formatters_config = DeyeWebFormattersConfig()

    for section in self._registers_sections:
      for reg in section.registers:
        # Add the register itself
        unique_registers.add(reg.name)
        # Find a formatter for this specific register
        formatter = formatters_config.get_formatter_for_register(reg.name)
        # Add all auxiliary registers required by this formatter
        unique_registers.update(formatter.used_registers)

    # Convert the final set back to a list
    self._used_registers = list(unique_registers)

    self._writable_registers = [reg.name for section in self._writable_sections for reg in section.registers]

  @abstractmethod
  def build_sections(self, registers: DeyeRegisters) -> List[DeyeWebBaseSection]:
    pass

  @property
  def sections(self) -> List[DeyeWebBaseSection]:
    return self._sections

  @property
  def registers_sections(self) -> List[DeyeWebRegistersSection]:
    return self._registers_sections

  @property
  def writable_sections(self) -> List[DeyeWebRegistersSection]:
    return self._writable_sections

  @property
  def used_registers(self) -> List[str]:
    return self._used_registers

  @property
  def writable_registers(self) -> List[str]:
    return self._writable_registers

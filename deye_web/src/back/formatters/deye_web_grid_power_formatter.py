from typing import Any

from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.registers.enum.deye_grid_state import DeyeGridState
from deye_web.src.back.formatters.deye_web_threshold_formatter import DeyeWebThresholdFormatter
from deye_web.src.deye_web_color import DeyeWebColor
from deye_web.src.deye_web_constants import DeyeWebConstants

class DeyeWebGridPowerFormatter(DeyeWebThresholdFormatter):
  def __init__(
    self,
    threshold1: float,
    threshold2: float,
  ) -> None:
    super().__init__(
      threshold1,
      threshold2,
      DeyeWebConstants.threshold_reversed_colors,
    )

  def get_register_value(self, register: DeyeRegister) -> Any:
    return abs(register.value)

  def get_color(self, registers: DeyeRegisters, register: DeyeRegister) -> DeyeWebColor:
    grid_state = registers.grid_state_register.value
    if grid_state == DeyeGridState.on_grid:
      return super().get_color(registers, register)
    return DeyeWebColor.gray

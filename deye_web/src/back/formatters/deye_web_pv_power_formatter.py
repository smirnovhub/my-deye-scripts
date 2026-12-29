from common.utils.daytime_utils import DayTimeUtils
from common.utils.env_utils import EnvUtils
from deye.src.registers.deye_register import DeyeRegister
from deye.src.registers.deye_registers import DeyeRegisters
from deye_web.src.back.formatters.deye_web_threshold_formatter import DeyeWebThresholdFormatter
from deye_web.src.deye_web_color import DeyeWebColor
from deye_web.src.deye_web_constants import DeyeWebConstants

class DeyeWebPvPowerFormatter(DeyeWebThresholdFormatter):
  def __init__(
    self,
    threshold1: float,
    threshold2: float,
  ) -> None:
    super().__init__(
      threshold1,
      threshold2,
      DeyeWebConstants.threshold_colors,
      will_affect_tab_color = False,
    )

    self.daytime_utils = DayTimeUtils(EnvUtils.get_gps_latitude(), EnvUtils.get_gps_longitude())

  def get_color(self, registers: DeyeRegisters, register: DeyeRegister) -> DeyeWebColor:
    if self.daytime_utils.is_day_time():
      return super().get_color(registers, register)
    return DeyeWebColor.gray

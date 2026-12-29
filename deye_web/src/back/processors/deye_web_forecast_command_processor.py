from typing import Any, Dict

from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.utils.battery_forecast_utils import BatteryForecastType
from deye.src.utils.battery_forecast_utils import BatteryForecastUtils
from deye.src.utils.deye_utils import DeyeUtils
from deye_web.src.back.deye_web_remote_command import DeyeWebRemoteCommand
from deye_web.src.back.processors.deye_web_base_command_processor import DeyeWebBaseCommandProcessor
from deye_web.src.back.registers.deye_web_forecast_registers import DeyeWebForecastRegisters
from deye_web.src.deye_web_color import DeyeWebColor
from deye_web.src.deye_web_constants import DeyeWebConstants
from deye_web.src.deye_web_section import DeyeWebSection
from deye_web.src.deye_web_utils import DeyeWebUtils

class DeyeWebForecastCommandProcessor(DeyeWebBaseCommandProcessor):
  def __init__(self) -> None:
    super().__init__([
      DeyeWebRemoteCommand.get_forecast_by_percent,
      DeyeWebRemoteCommand.get_forecast_by_time,
    ])

  async def get_command_result(
    self,
    command: DeyeWebRemoteCommand,
    json_data: Dict[str, Any],
  ) -> Dict[str, str]:
    section_id = DeyeWebUtils.short(DeyeWebSection.forecast.title)
    try:
      return await self._get_command_result_internal(section_id, command)
    except Exception as e:
      return {section_id: f'<p style="color: red;"><b>Error: {e}</b></p>'}

  async def _get_command_result_internal(
    self,
    section_id: str,
    command: DeyeWebRemoteCommand,
  ) -> Dict[str, str]:
    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      name = "deyeweb",
      loggers = self.loggers.loggers,
      caching_time = 5,
      socket_timeout = 5,
      register_creator = lambda prefix: DeyeWebForecastRegisters(prefix),
    )

    try:
      await holder.read_registers()
    finally:
      holder.disconnect()

    result: Dict[str, str] = {}
    colors: Dict[str, DeyeWebColor] = {}

    for inverter, registers in holder.all_registers.items():
      for register in registers.all_registers:
        if register.name not in self.sections_holder.used_registers:
          continue

        if register.avg_type == DeyeRegisterAverageType.only_master and inverter != self.loggers.master.name:
          continue

        if not register.can_accumulate and inverter == self.loggers.accumulated_registers_prefix:
          continue

        reg_id = DeyeWebUtils.short(f"{inverter}_{register.name}")
        result[reg_id] = DeyeWebUtils.clean(
          self.make_register_value(
            inverter = inverter,
            holder = holder,
            register = register,
            colors = colors,
          ))

    spacing = DeyeWebConstants.spacing_between_elements

    style_id1 = self.style_manager.register_style(
      DeyeWebConstants.item_td_style_with_color.format(DeyeWebColor.gray.color))
    style_id2 = self.style_manager.register_style(DeyeWebConstants.item_td_style)
    style_id3 = self.style_manager.register_style(f"border-collapse: separate; border-spacing: {spacing}px;")

    try:
      if command == DeyeWebRemoteCommand.get_forecast_by_percent:
        forecast = BatteryForecastUtils.get_forecast_by_percent(
          battery_capacity = holder.master_registers.battery_capacity_register.value,
          battery_soc = holder.master_registers.battery_soc_register.value,
          battery_current = holder.accumulated_registers.battery_current_register.value,
        )
      else:
        forecast = BatteryForecastUtils.get_forecast_by_time(
          battery_capacity = holder.master_registers.battery_capacity_register.value,
          battery_soc = holder.master_registers.battery_soc_register.value,
          battery_current = holder.accumulated_registers.battery_current_register.value,
        )
    except Exception as e:
      result_str = f"""
          <table class="{style_id3}">
            <tr>
              <td class="{style_id1} {style_id2}">
                {e}
              </td>
            </tr>
          </tdble>
        """
      result[section_id] = result_str

      style_id = DeyeWebConstants.styles_template.format(command.name)
      result[style_id] = self.style_manager.generate_css()

      return result

    color = DeyeWebColor.green if forecast.type == BatteryForecastType.charge else DeyeWebColor.yellow
    style_id4 = self.style_manager.register_style(DeyeWebConstants.item_td_style_with_color.format(color.color))

    result_str = ""

    result_str += f"""
        <table class="{style_id3}">
          <tr>
            <td colspan="3" class="{style_id2} {style_id4}">
      """

    if forecast.type == BatteryForecastType.charge:
      result_str += "Charge forecast"
    else:
      result_str += "Discharge forecast"

    result_str += """
          </td>
        </tr>
      """

    for item in forecast.items:
      soc_date_str = DeyeUtils.format_end_date(item.date)
      date, time = [item.strip() for item in soc_date_str.split(",")]
      result_str += f"""
          <tr>
            <td class="{style_id2} {style_id4}">{item.soc}%</td>
            <td class="{style_id2} {style_id4}">{date}</td>
            <td class="{style_id2} {style_id4}">{time}</td>
          </tr>
        """

    result_str += "</table>"

    result[section_id] = result_str

    style_id = DeyeWebConstants.styles_template.format(command.name)
    result[style_id] = self.style_manager.generate_css()

    return result

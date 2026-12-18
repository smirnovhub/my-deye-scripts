from deye_web.src.deye_web_utils import DeyeWebUtils
from deye_web.src.deye_web_constants import DeyeWebConstants
from deye_web.src.deye_web_color import DeyeWebColor
from deye_web.src.back.formatters.deye_web_base_formatter import DeyeWebBaseFormatter
from deye.src.registers.enum.deye_grid_state import DeyeGridState
from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye.src.registers.deye_register import DeyeRegister

class DeyeWebGridStateFormatter(DeyeWebBaseFormatter):
  def format_register(
    self,
    inverter: str,
    holder: DeyeRegistersHolderAsync,
    register: DeyeRegister,
  ) -> str:
    value = self.get_formatted_value(register)
    registers = holder.all_registers[inverter]
    grid_state = registers.grid_state_register.value
    color = DeyeWebColor.green if grid_state == DeyeGridState.on_grid else DeyeWebColor.red

    style_id1 = self.style_manager.register_style(DeyeWebConstants.item_td_style)
    style_id2 = self.style_manager.register_style(DeyeWebConstants.item_td_style_with_color.format(color.color))

    onclick = self.get_onclick(registers, register)

    cursor_style = self.get_cursor(registers, register)
    cursor_style_id = self.style_manager.register_style(cursor_style)

    return f"""
      {DeyeWebUtils.begin_comment(self)}
      <table>
        <tr>
          <td {onclick} class="{style_id1} {style_id2} {cursor_style_id}">
            {value}
          </td>
        </tr>
      </table>
      {DeyeWebUtils.end_comment(self)}
    """.strip()

from typing import Any, Dict

from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye_web.src.back.deye_web_colors_calculator import DeyeWebColorsCalculator
from deye_web.src.back.deye_web_remote_command import DeyeWebRemoteCommand
from deye_web.src.back.processors.deye_web_base_command_processor import DeyeWebBaseCommandProcessor
from deye_web.src.back.registers.deye_web_custom_registers import DeyeWebCustomRegisters
from deye_web.src.deye_web_color import DeyeWebColor
from deye_web.src.deye_web_constants import DeyeWebConstants
from deye_web.src.deye_web_utils import DeyeWebUtils

class DeyeWebReadRegistersCommandProcessor(DeyeWebBaseCommandProcessor):
  def __init__(self) -> None:
    super().__init__([DeyeWebRemoteCommand.read_registers])

  async def get_command_result(
    self,
    command: DeyeWebRemoteCommand,
    json_data: Dict[str, Any],
  ) -> Dict[str, str]:
    # Will throw is there is no session id
    session_id = DeyeWebUtils.get_session_id(json_data)

    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      name = "deyeweb",
      loggers = self.loggers.loggers,
      caching_time = 5,
      socket_timeout = 5,
      register_creator = lambda prefix: DeyeWebCustomRegisters(
        register_names = self.sections_holder.used_registers,
        prefix = prefix,
      ),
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

        id = DeyeWebUtils.short(f"{inverter}_{register.name}")
        result[id] = DeyeWebUtils.clean(
          self.make_register_value(
            inverter = inverter,
            holder = holder,
            register = register,
            colors = colors,
          ))

    registers = holder.master_registers
    for register in registers.all_registers:
      if register.name not in self.sections_holder.used_registers:
        continue

      builder = self.selections_builder_config.get_selection_builder_for_register(register.name)
      selections = builder.build_selections(holder, register)
      result.update(selections)

    colors_calculator = DeyeWebColorsCalculator(self.sections_holder, session_id)

    selection_colors = colors_calculator.get_sections_colors(colors)
    result.update(selection_colors)

    colors_calculator.save_colors(colors)

    style_id = DeyeWebConstants.styles_template.format(command.name)
    result[style_id] = self.style_manager.generate_css()

    return result

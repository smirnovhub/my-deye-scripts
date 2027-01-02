import telebot

from typing import Dict

from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye.src.utils.battery_forecast_utils import BatteryForecastOrderType
from deye.src.utils.battery_forecast_utils import BatteryForecastType
from deye.src.utils.battery_forecast_utils import BatteryForecastUtils
from deye.src.utils.deye_utils import DeyeUtils
from deye_telebot.src.choices.telebot_command_choice import CommandChoice
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.registers.forecast_registers import ForecastRegisters
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotMenuBatteryForecastBase(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
    command: TelebotMenuItem,
    order_type: BatteryForecastOrderType,
  ) -> None:
    super().__init__(context)
    self.deye_loggers = context.deye_loggers
    self.deye_helper = context.deye_helper
    self.cmd = command
    self.order_type = order_type

  @property
  def command(self) -> TelebotMenuItem:
    return self.cmd

  async def process_message(self, message: telebot.types.Message) -> None:
    if message.from_user is None:
      raise ValueError("message.from_user is None")

    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      loggers = self.deye_loggers.loggers,
      register_creator = lambda prefix: ForecastRegisters(prefix),
      **TelebotDeyeHelper.holder_kwargs,
    )

    try:
      await holder.read_registers()
    finally:
      holder.disconnect()

    result = f"<b>Inverter: {self.deye_loggers.accumulated_registers_prefix}</b>\n"

    try:
      result += self.deye_helper.get_register_values(holder.accumulated_registers.all_registers)

      if self.order_type == BatteryForecastOrderType.by_percent:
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

      if forecast.type == BatteryForecastType.charge:
        result += "<b>Charge forecast:</b>\n"
      else:
        result += "<b>Discharge forecast:</b>\n"

      for item in forecast.items:
        soc_date_str = DeyeUtils.format_end_date(item.date)
        result += f"{item.soc}%: {soc_date_str}\n"

      choices: Dict[str, str] = {}

      if self.auth_helper.is_menu_item_allowed(message.from_user.id, TelebotMenuItem.deye_battery_forecast_by_percent):
        choices["By percent"] = f"/{TelebotMenuItem.deye_battery_forecast_by_percent.command}"

      if self.auth_helper.is_menu_item_allowed(message.from_user.id, TelebotMenuItem.deye_battery_forecast_by_time):
        choices["By time"] = f"/{TelebotMenuItem.deye_battery_forecast_by_time.command}"

      await CommandChoice.ask_command_choice(
        self.bot,
        message.chat.id,
        result,
        choices,
        max_per_row = 2,
      )
    except Exception as e:
      await self.bot.send_message(
        message.chat.id,
        f"{result}{TelebotUtils.escape_html(str(e))}",
        parse_mode = "HTML",
      )

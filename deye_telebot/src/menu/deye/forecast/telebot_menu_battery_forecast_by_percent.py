from deye.src.utils.battery_forecast_utils import BatteryForecastOrderType
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.forecast.telebot_menu_battery_forecast_base import TelebotMenuBatteryForecastBase
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem

class TelebotMenuBatteryForecastByPercent(TelebotMenuBatteryForecastBase):
  def __init__(
    self,
    context: TelebotMenuContext,
  ) -> None:
    super().__init__(
      context,
      command = TelebotMenuItem.deye_battery_forecast_by_percent,
      order_type = BatteryForecastOrderType.by_percent,
    )

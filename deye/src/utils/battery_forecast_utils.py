from typing import List, Optional

from enum import Enum, auto
from dataclasses import dataclass
from datetime import datetime, timedelta

from common.exceptions.deye_exceptions import DeyeValueException

class BatteryForecastType(Enum):
  charge = auto()
  discharge = auto()

class BatteryForecastOrderType(Enum):
  by_percent = auto()
  by_time = auto()

@dataclass
class BatteryForecastItem:
  soc: int
  date: datetime

@dataclass
class BatteryForecastData:
  type: BatteryForecastType
  order_type: BatteryForecastOrderType
  items: List[BatteryForecastItem]

class BatteryForecastUtils:
  forecast_lower_soc = 10

  @staticmethod
  def get_forecast_by_percent(
    battery_soc: int,
    battery_capacity: int,
    battery_current: float,
    percent_step: int = 5,
  ) -> BatteryForecastData:
    if abs(battery_current) < 0.1:
      raise DeyeValueException('Battery is in idle mode')

    if battery_current > 0:
      return BatteryForecastUtils.get_discharge_forecast_by_percent(
        battery_soc,
        battery_capacity,
        battery_current,
        percent_step,
      )
    else:
      return BatteryForecastUtils.get_charge_forecast_by_percent(
        battery_soc,
        battery_capacity,
        battery_current,
        percent_step,
      )

  @staticmethod
  def get_forecast_by_time(
    battery_soc: int,
    battery_capacity: int,
    battery_current: float,
    max_items: int = 25,
  ) -> BatteryForecastData:
    if abs(battery_current) < 0.1:
      raise DeyeValueException('Battery is in idle mode')

    def get_forecast(step_timedelta: timedelta, skip_duplicated_soc: bool = False) -> BatteryForecastData:
      if battery_current > 0:
        return BatteryForecastUtils.get_discharge_forecast_by_time(
          battery_soc = battery_soc,
          battery_capacity = battery_capacity,
          battery_current = battery_current,
          step_timedelta = step_timedelta,
          max_items = max_items + 3,
          skip_duplicated_soc = skip_duplicated_soc,
        )
      else:
        return BatteryForecastUtils.get_charge_forecast_by_time(
          battery_soc = battery_soc,
          battery_capacity = battery_capacity,
          battery_current = battery_current,
          step_timedelta = step_timedelta,
          max_items = max_items + 3,
          skip_duplicated_soc = skip_duplicated_soc,
        )

    steps = {
      5: False,
      10: False,
      15: False,
      30: False,
      60: True,
      120: True,
      180: True,
      240: True,
      300: True,
    }

    last_forecast: Optional[BatteryForecastData] = None

    for step, skip in steps.items():
      forecast = get_forecast(timedelta(minutes = step), skip)
      last_forecast = forecast
      if len(forecast.items) <= max_items:
        return forecast

    if last_forecast is None:
      raise DeyeValueException('Forecast steps are empty')

    return BatteryForecastData(
      type = last_forecast.type,
      order_type = last_forecast.order_type,
      items = last_forecast.items[:max_items - 1] + [last_forecast.items[-1]],
    )

  ############ BY PERCENT ############

  @staticmethod
  def get_charge_forecast_by_percent(
    battery_soc: int,
    battery_capacity: int,
    battery_current: float,
    percent_step: int = 5,
  ) -> BatteryForecastData:
    if abs(battery_current) < 0.1:
      raise DeyeValueException('Battery is in idle mode')

    if battery_current > 0:
      raise DeyeValueException('Battery is discharging')

    soc = battery_soc - battery_soc % percent_step

    if soc >= 100:
      raise DeyeValueException('Battery is fully charged')

    items: List[BatteryForecastItem] = []

    charge_lost_coef = BatteryForecastUtils.get_charge_lost_coef(battery_current)

    now = datetime.now()

    while True:
      soc += percent_step

      if soc > 100:
        break

      if soc <= battery_soc:
        continue

      soc_delta = soc - battery_soc

      capacity = battery_capacity * (soc_delta / 100) * charge_lost_coef
      hours_to_soc = abs(capacity / battery_current)
      soc_date = now + timedelta(hours = hours_to_soc)

      items.append(BatteryForecastItem(
        soc = round(soc),
        date = soc_date,
      ))

    return BatteryForecastData(
      type = BatteryForecastType.charge,
      order_type = BatteryForecastOrderType.by_percent,
      items = items,
    )

  @staticmethod
  def get_discharge_forecast_by_percent(
    battery_soc: int,
    battery_capacity: int,
    battery_current: float,
    percent_step: int = 5,
  ) -> BatteryForecastData:
    # For tests
    if battery_soc > 100:
      raise DeyeValueException('Battery is overcharged')

    if abs(battery_current) < 0.1:
      raise DeyeValueException('Battery is in idle mode')

    if battery_current < 0:
      raise DeyeValueException('Battery is charging')

    items: List[BatteryForecastItem] = []

    soc = battery_soc - battery_soc % percent_step

    if soc == battery_soc:
      soc -= percent_step

    now = datetime.now()

    while soc >= BatteryForecastUtils.forecast_lower_soc:
      soc_delta = battery_soc - soc
      capacity = battery_capacity * (soc_delta / 100)
      hours_to_soc = abs(capacity / battery_current)
      soc_date = now + timedelta(hours = hours_to_soc)

      items.append(BatteryForecastItem(
        soc = round(soc),
        date = soc_date,
      ))

      soc -= percent_step

    return BatteryForecastData(
      type = BatteryForecastType.discharge,
      order_type = BatteryForecastOrderType.by_percent,
      items = items,
    )

  ############ BY TIME ############

  @staticmethod
  def get_charge_forecast_by_time(
    battery_soc: int,
    battery_capacity: int,
    battery_current: float,
    step_timedelta: timedelta,
    max_items: int,
    skip_duplicated_soc: bool = False,
  ) -> BatteryForecastData:
    if abs(battery_current) < 0.1:
      raise DeyeValueException('Battery is in idle mode')

    if battery_current > 0:
      raise DeyeValueException('Battery is discharging')

    if battery_soc >= 100:
      raise DeyeValueException('Battery is fully charged')

    items: List[BatteryForecastItem] = []

    now = datetime.now()

    # Align start time upward
    step_seconds = step_timedelta.total_seconds()
    now_seconds = now.timestamp()
    remainder = now_seconds % step_seconds

    charge_lost_coef = BatteryForecastUtils.get_charge_lost_coef(battery_current)

    if remainder == 0:
      aligned_seconds = now_seconds
    else:
      aligned_seconds = now_seconds + (step_seconds - remainder)

    t = datetime.fromtimestamp(aligned_seconds)

    while True:
      # Compute elapsed hours from now
      hours_passed = (t - now).total_seconds() / 3600.0

      # Compute charged energy in kWh (negative current indicates charging)
      charged = hours_passed * abs(battery_current)

      # Convert charged energy to SOC percentage
      soc_gain = (charged / battery_capacity) * 100.0

      # Account for charge inefficiency
      soc_gain = soc_gain / charge_lost_coef

      forecast_soc = battery_soc + soc_gain

      if forecast_soc > 100:
        break

      soc = round(forecast_soc)

      if skip_duplicated_soc and items and soc == items[-1].soc:
        t += step_timedelta
        continue

      items.append(BatteryForecastItem(
        soc = soc,
        date = t,
      ))

      if len(items) > max_items:
        break

      t += step_timedelta

    # Add final 100% element if last SOC is below 100
    last_soc = items[-1].soc if items else battery_soc
    if last_soc < 100:
      remaining_soc = 100 - battery_soc
      hours_needed = (remaining_soc * charge_lost_coef * battery_capacity) / (100.0 * abs(battery_current))
      final_time = now + timedelta(hours = hours_needed)
      items.append(BatteryForecastItem(
        soc = 100,
        date = final_time,
      ))

    return BatteryForecastData(
      type = BatteryForecastType.charge,
      order_type = BatteryForecastOrderType.by_time,
      items = items,
    )

  @staticmethod
  def get_discharge_forecast_by_time(
    battery_soc: int,
    battery_capacity: int,
    battery_current: float,
    step_timedelta: timedelta,
    max_items: int,
    skip_duplicated_soc: bool = False,
  ) -> BatteryForecastData:
    # For tests
    if battery_soc > 100:
      raise DeyeValueException('Battery is overcharged')

    if abs(battery_current) < 0.1:
      raise DeyeValueException('Battery is in idle mode')

    if battery_current < 0:
      raise DeyeValueException('Battery is charging')

    items: List[BatteryForecastItem] = []

    now = datetime.now()

    # Align t upward to this step
    step_seconds = step_timedelta.total_seconds()
    now_seconds = now.timestamp()
    remainder = now_seconds % step_seconds

    if remainder == 0:
      aligned_seconds = now_seconds
    else:
      aligned_seconds = now_seconds + (step_seconds - remainder)

    t = datetime.fromtimestamp(aligned_seconds)

    while True:
      hours_passed = (t - now).total_seconds() / 3600.0
      discharged = hours_passed * battery_current
      soc_drop = (discharged / battery_capacity) * 100.0
      forecast_soc = battery_soc - soc_drop

      if forecast_soc < BatteryForecastUtils.forecast_lower_soc:
        break

      soc = round(forecast_soc)

      if skip_duplicated_soc and items and soc == items[-1].soc:
        t += step_timedelta
        continue

      items.append(BatteryForecastItem(
        soc = soc,
        date = t,
      ))

      if len(items) > max_items:
        break

      t += step_timedelta

    # Add final SOC element if last SOC is above forecast_lower_soc
    if items and items[-1].soc > BatteryForecastUtils.forecast_lower_soc:
      soc_delta = battery_soc - BatteryForecastUtils.forecast_lower_soc
      capacity = battery_capacity * (soc_delta / 100.0)

      # Calculate exact hours to reach final SOC
      hours_to_soc = abs(capacity / battery_current)

      # Exact datetime for final SOC
      soc_date = now + timedelta(hours = hours_to_soc)

      # Append the final SOC point
      items.append(BatteryForecastItem(
        soc = BatteryForecastUtils.forecast_lower_soc,
        date = soc_date,
      ))

    return BatteryForecastData(
      type = BatteryForecastType.discharge,
      order_type = BatteryForecastOrderType.by_time,
      items = items,
    )

  @staticmethod
  def get_charge_lost_coef(battery_current: float) -> float:
    battery_current = abs(battery_current)

    current1, coef1 = 3, 1.3
    current2, coef2 = 25, 1.0

    # Compute the slope of the line
    slope = (coef2 - coef1) / (current2 - current1)

    # Apply the linear interpolation formula
    charge_lost_coef = coef1 + slope * (battery_current - current1)

    if charge_lost_coef < 1:
      charge_lost_coef = 1

    return charge_lost_coef

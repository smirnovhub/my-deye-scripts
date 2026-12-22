from typing import Any, Dict, List
from datetime import date, datetime, MINYEAR

from dataclasses import dataclass, field
from mashumaro.mixins.json import DataClassJSONMixin

from common.current_limit.current_limit_config_group import CurrentLimitConfigGroup

@dataclass
class CurrentLimitConfigDto(DataClassJSONMixin):
  """
  Data transfer object representing the static configuration for current limit
  """
  SELECTION_VALUES_KEY = "selection_values"
  SELECTION_GROUP_KEY = "selection_group"

  MONTH_TO_NUMBER = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
  }

  def __post_init__(self) -> None:
    self.winter_start_month = self.winter_start_month.capitalize()
    self.winter_end_month = self.winter_end_month.capitalize()

  def __pre_serialize__(self) -> CurrentLimitConfigDto:
    self.winter_start_month = self.winter_start_month.capitalize()
    self.winter_end_month = self.winter_end_month.capitalize()
    return self

  max_charge_current: int = field(
    default = 60,
    metadata = {
      SELECTION_VALUES_KEY: [
        [45, 50, 55, 60],
        [65, 70, 75, 80],
      ],
      SELECTION_GROUP_KEY: CurrentLimitConfigGroup.charging,
    },
  )

  stop_charge_current: int = field(
    default = 0,
    metadata = {
      SELECTION_VALUES_KEY: [
        [0, 1, 2, 3],
      ],
      SELECTION_GROUP_KEY: CurrentLimitConfigGroup.charging,
    },
  )

  charge_force_coef: float = field(
    default = 2.0,
    metadata = {
      SELECTION_VALUES_KEY: [
        [1.5, 2.0, 2.5, 3.0],
        [3.5, 4.0, 4.5, 5.0],
      ],
      SELECTION_GROUP_KEY: CurrentLimitConfigGroup.charging,
    },
  )

  days_between_full_charge: int = field(
    default = 15,
    metadata = {
      SELECTION_VALUES_KEY: [
        [7, 10, 15],
        [20, 25, 30],
      ],
      SELECTION_GROUP_KEY: CurrentLimitConfigGroup.charging,
    },
  )

  winter_start_month: str = field(
    default = "Nov",
    metadata = {
      SELECTION_VALUES_KEY: [
        ["Jan", "Feb", "Mar", "Apr"],
        ["May", "Jun", "Jul", "Aug"],
        ["Sep", "Oct", "Nov", "Dec"],
      ],
      SELECTION_GROUP_KEY: CurrentLimitConfigGroup.winter,
    },
  )

  winter_start_day: int = field(
    default = 15,
    metadata = {
      SELECTION_VALUES_KEY: [
        [1, 2, 3, 4, 5],
        [6, 7, 8, 9, 10],
        [11, 12, 13, 14, 15],
        [16, 17, 18, 19, 20],
        [21, 22, 23, 24, 25],
        [26, 27, 28, 29, 30],
      ],
      SELECTION_GROUP_KEY:
      CurrentLimitConfigGroup.winter,
    },
  )

  winter_end_month: str = field(
    default = "Mar",
    metadata = {
      SELECTION_VALUES_KEY: [
        ["Jan", "Feb", "Mar", "Apr"],
        ["May", "Jun", "Jul", "Aug"],
        ["Sep", "Oct", "Nov", "Dec"],
      ],
      SELECTION_GROUP_KEY: CurrentLimitConfigGroup.winter,
    },
  )

  winter_end_day: int = field(
    default = 1,
    metadata = {
      SELECTION_VALUES_KEY: [
        [1, 2, 3, 4, 5],
        [6, 7, 8, 9, 10],
        [11, 12, 13, 14, 15],
        [16, 17, 18, 19, 20],
        [21, 22, 23, 24, 25],
        [26, 27, 28, 29, 30],
      ],
      SELECTION_GROUP_KEY:
      CurrentLimitConfigGroup.winter,
    },
  )

  dont_regulate_dates: List[date] = field(default_factory = list)

  def validate(self) -> None:
    # Validate dates to catch invalid days like Feb 31
    try:
      start_month = self.MONTH_TO_NUMBER[self.winter_start_month.lower()]
    except (KeyError, AttributeError) as e:
      raise ValueError(f"Invalid winter start month: {e}") from e

    try:
      date(MINYEAR, start_month, self.winter_start_day)
    except (ValueError, TypeError) as e:
      raise ValueError(f"Invalid winter start date: {e}") from e

    try:
      end_month = self.MONTH_TO_NUMBER[self.winter_end_month.lower()]
    except (KeyError, AttributeError) as e:
      raise ValueError(f"Invalid winter end month: {e}") from e

    try:
      date(MINYEAR, end_month, self.winter_end_day)
    except (ValueError, TypeError) as e:
      raise ValueError(f"Invalid winter end date: {e}") from e

  @property
  def is_winter(self) -> bool:
    # Run validation first
    self.validate()

    # Get current date as a (month, day) tuple
    now = datetime.now()
    current = (now.month, now.day)

    # Normalize month abbreviations to numbers for tuple comparison
    start_month = self.MONTH_TO_NUMBER[self.winter_start_month.lower()]
    end_month = self.MONTH_TO_NUMBER[self.winter_end_month.lower()]

    start = (start_month, self.winter_start_day)
    end = (end_month, self.winter_end_day)

    if start <= end:
      # Normal case within one calendar year.
      return start <= current < end

    # Cross-year case such as Nov 15 to Mar 1.
    return current >= start or current < end

  @property
  def do_not_regulate(self) -> bool:
    return date.today() in self.dont_regulate_dates

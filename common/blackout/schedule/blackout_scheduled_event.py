from datetime import datetime
from dataclasses import dataclass

from mashumaro.config import BaseConfig
from mashumaro.mixins.json import DataClassJSONMixin
from mashumaro.types import SerializationStrategy

from common.blackout.enum.blackout_action import BlackoutAction

class MyDateTimeStrategy(SerializationStrategy):
  # Serializing datetime to your specific string format
  def serialize(self, value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")

  # Deserializing string back to datetime object
  def deserialize(self, value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")

class SchedulerActionStrategy(SerializationStrategy):
  # Serializing enum member to its name (string)
  def serialize(self, value: BlackoutAction) -> str:
    return value.name

  # Deserializing string name back to enum member
  def deserialize(self, value: str) -> BlackoutAction:
    try:
      return BlackoutAction[value]
    except (KeyError, TypeError):
      return BlackoutAction.empty

@dataclass
class BlackoutScheduledEvent(DataClassJSONMixin):
  # Event data/time in format 2026-03-16 23:15:47
  date: datetime
  # Any arbitrary event name for visual representation
  name: str
  # Action name of event (turn off grid, stop charging, move to battery, etc.)
  action: BlackoutAction

  @property
  def date_str(self) -> str:
    # Format datetime to string without seconds
    return self.date.strftime("%Y-%m-%d %H:%M")

  class Config(BaseConfig):
    # Apply strategies to specific types in this class
    serialization_strategy = {
      datetime: MyDateTimeStrategy(),
      BlackoutAction: SchedulerActionStrategy(),
    }

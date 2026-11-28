from dataclasses import dataclass
from datetime import datetime, timezone

from mashumaro.config import BaseConfig
from mashumaro.mixins.json import DataClassJSONMixin
from mashumaro.types import SerializationStrategy

class MyDateTimeStrategy(SerializationStrategy):
  # Serializing datetime to your specific string format
  def serialize(self, value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()

  # Deserializing string back to datetime object
  def deserialize(self, value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(timezone.utc)

@dataclass
class OutageGridState(DataClassJSONMixin):
  date: datetime
  state: str

  class Config(BaseConfig):
    # Apply strategies to specific types in this class
    serialization_strategy = {
      datetime: MyDateTimeStrategy(),
    }

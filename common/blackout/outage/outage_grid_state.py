from dataclasses import dataclass
from datetime import datetime, timezone

from mashumaro.config import BaseConfig
from mashumaro.mixins.json import DataClassJSONMixin
from mashumaro.types import SerializationStrategy

EPOCH_MIN = datetime.min.replace(tzinfo = timezone.utc) # noqa: UP017

class MyDateTimeStrategy(SerializationStrategy):
  # Serializing datetime to your specific string format
  def serialize(self, value: datetime) -> str:
    return value.astimezone().isoformat()

  # Deserializing string back to datetime object
  def deserialize(self, value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone()

@dataclass
class OutageGridState(DataClassJSONMixin):
  date: datetime = EPOCH_MIN
  state: str = "Unknown"

  class Config(BaseConfig):
    # Apply strategies to specific types in this class
    serialization_strategy = {
      datetime: MyDateTimeStrategy(),
    }

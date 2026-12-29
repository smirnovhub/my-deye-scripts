from enum import Enum

class DeyeRegisterType(Enum):
  _description: str

  holding = "holding registers"
  input = "input registers"

  @property
  def description(self) -> str:
    return self._description

  def __new__(cls, value: str) -> "DeyeRegisterType":
    obj = object.__new__(cls)
    obj._description = value
    obj._value_ = value
    return obj

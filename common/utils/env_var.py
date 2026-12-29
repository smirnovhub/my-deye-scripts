import os
import re

from typing import Callable, Optional, Union

class EnvVar:
  def __init__(
    self,
    name: str,
    default: str,
    description: str,
    value_getter: Optional[Callable[[], Union[str, int, float]]] = None,
  ) -> None:
    self._name = name
    self._default = default
    self._description = description

    self._value_getter = value_getter
    self._value = os.getenv(name, default).strip()

  @property
  def name(self) -> str:
    return self._name

  @property
  def default(self) -> str:
    return self._default

  @property
  def description(self) -> str:
    return self._description

  @property
  def value(self) -> str:
    return str(self._value_getter()) if self._value_getter else self._value

  def as_not_empty_value(self) -> str:
    val = self.value.strip()
    if not val:
      raise RuntimeError(f"Environment variable '{self._name}' is not set")
    return val

  def as_not_empty_filtered_value(self) -> str:
    if not self.value:
      raise RuntimeError(f"Environment variable '{self._name}' is not set")

    val = self.as_filtered_value()
    if not val:
      raise RuntimeError(f"Environment variable '{self._name}' is empty")

    return val

  def as_filtered_value(self) -> str:
    return re.sub(r"[^a-zA-Z0-9-]+", "-", self.value).strip("-")

  def as_int(self) -> int:
    return int(self.as_not_empty_value())

  def as_float(self) -> float:
    return float(self.as_not_empty_value())

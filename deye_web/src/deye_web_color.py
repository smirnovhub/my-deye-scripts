from enum import Enum

class DeyeWebColor(Enum):
  # Needed to pass mypy checks
  _id: int
  _color: str

  # The id field defines the color sequence:
  # light green -> green -> light yellow -> yellow etc.
  gray = (0, "#dddddd")

  light_green = (1, "#c1ffd1")
  green = (2, "#20db50")

  light_yellow = (3, "#fff0b3")
  yellow = (4, "#ffcc00")

  light_red = (5, "#ffb3b3")
  red = (6, "#ff4d4d")

  def __init__(self, color_id: int, hex_color: str) -> None:
    self._id = color_id
    self._color = hex_color

  @property
  def id(self) -> int:
    return self._id

  @property
  def color(self) -> str:
    return self._color

from typing import List, Optional

from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode

class SequentialChoiceButton(ButtonNode):
  def __init__(
    self,
    text: str,
    data: str = "",
    key: str = "",
    add_cancel_button: bool = False,
    max_children_per_row: int = 3,
    children: Optional[List["SequentialChoiceButton"]] = None,
  ) -> None:
    super().__init__(
      text = text,
      data = data,
      key = key,
    )

    self._add_cancel_button = add_cancel_button
    self._max_children_per_row = max_children_per_row
    self._children = children if children else []

  @property
  def add_cancel_button(self) -> bool:
    return self._add_cancel_button

  @property
  def max_children_per_row(self) -> int:
    return self._max_children_per_row

  @property
  def children(self) -> List["SequentialChoiceButton"]:
    return self._children

import hashlib

from deye_telebot.src.navigator.buttons.button_style import ButtonStyle

class ButtonNode:
  def __init__(
    self,
    text: str,
    data: str = "",
    key: str = "",
    style: ButtonStyle = ButtonStyle.default,
  ) -> None:
    self._text = text
    self._data = data
    self._style = style
    self._key = key
    self._id = self._get_id()

  @property
  def text(self) -> str:
    return self._text

  @property
  def data(self) -> str:
    return self._data

  @property
  def style(self) -> ButtonStyle:
    return self._style

  @property
  def key(self) -> str:
    return self._key

  @property
  def id(self) -> str:
    return self._id

  def set_key(self, key: str) -> None:
    self._key = key
    self._id = self._get_id()

  def _get_id(self) -> str:
    # Generate a stable ID based on text, data, style and key to persist across page updates
    raw_id = f"{self.text}:{self.data}:{self.style}:{self.key}".encode()
    return hashlib.md5(raw_id).hexdigest()[:10]

class BackButtonNode(ButtonNode):
  def __init__(
    self,
    data: str = "",
    key: str = "",
    style: ButtonStyle = ButtonStyle.default,
  ) -> None:
    super().__init__(
      text = "Back",
      data = data,
      key = key,
      style = style,
    )

class CancelButtonNode(ButtonNode):
  def __init__(
    self,
    data: str = "",
    key: str = "",
    style: ButtonStyle = ButtonStyle.default,
  ) -> None:
    super().__init__(
      text = "Cancel",
      data = data,
      key = key,
      style = style,
    )

class SwitchButtonNode(ButtonNode):
  def __init__(
    self,
    text: str,
    enabled: bool = True,
    data: str = "",
    key: str = "",
    style: ButtonStyle = ButtonStyle.default,
  ) -> None:
    self._enabled = enabled
    super().__init__(
      text = text,
      data = data,
      key = key,
      style = style,
    )

  @property
  def enabled(self) -> bool:
    return self._enabled

class BreakButtonNode(ButtonNode):
  row_break_str = "!break!"

  def __init__(self) -> None:
    super().__init__(text = BreakButtonNode.row_break_str)

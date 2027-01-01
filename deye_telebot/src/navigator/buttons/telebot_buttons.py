import hashlib

from deye_telebot.src.navigator.buttons.button_style import ButtonStyle

class ButtonNode:
  """
  Metadata and identity descriptor for an inline button on a navigation page
  """
  def __init__(
    self,
    text: str,
    data: str = "",
    key: str = "",
    style: ButtonStyle = ButtonStyle.default,
  ) -> None:
    """
    Initialize a button node and compute its initial identifier

    Args:
        text (str): Visible label on the button
        data (str): Optional callback payload or extra metadata
        key (str): Disambiguation key used in identifier generation
        style (ButtonStyle): Visual style variant for the button
    """
    self._text = text
    self._data = data
    self._style = style
    self._key = key
    self._id = self._get_id()

  @property
  def text(self) -> str:
    """
    Return the button label text
    """
    return self._text

  @property
  def data(self) -> str:
    """
    Return the button callback payload or extra metadata
    """
    return self._data

  @property
  def style(self) -> ButtonStyle:
    """
    Return the visual style variant of the button
    """
    return self._style

  @property
  def key(self) -> str:
    """
    Return the disambiguation key used for identifier calculation
    """
    return self._key

  @property
  def id(self) -> str:
    """
    Return the short deterministic identifier for the button
    """
    return self._id

  def set_key(self, key: str) -> None:
    """
    Update the disambiguation key and recalculate the button identifier

    Args:
        key (str): New key value
    """
    self._key = key
    self._id = self._get_id()

  def _get_id(self) -> str:
    # Generate a stable ID based on text, data, style and key to persist across page updates
    raw_id = f"{self.text}:{self.data}:{self.style}:{self.key}".encode()
    return hashlib.md5(raw_id).hexdigest()[:10]

class BackButtonNode(ButtonNode):
  """
  Preset button node for navigating back
  """
  def __init__(
    self,
    data: str = "",
    key: str = "",
    style: ButtonStyle = ButtonStyle.default,
  ) -> None:
    """
    Initialize a back button with the default label

    Args:
        data (str): Optional callback payload or extra metadata
        key (str): Disambiguation key used in identifier generation
        style (ButtonStyle): Visual style variant for the button
    """
    super().__init__(
      text = "Back",
      data = data,
      key = key,
      style = style,
    )

class CancelButtonNode(ButtonNode):
  """
  Preset button node for canceling the current action
  """
  def __init__(
    self,
    data: str = "",
    key: str = "",
    style: ButtonStyle = ButtonStyle.default,
  ) -> None:
    """
    Initialize a cancel button with the default label

    Args:
        data (str): Optional callback payload or extra metadata
        key (str): Disambiguation key used in identifier generation
        style (ButtonStyle): Visual style variant for the button
    """
    super().__init__(
      text = "Cancel",
      data = data,
      key = key,
      style = style,
    )

class SwitchButtonNode(ButtonNode):
  """
  Button node representing a toggleable setting or state
  """
  def __init__(
    self,
    text: str,
    enabled: bool = True,
    data: str = "",
    key: str = "",
    style: ButtonStyle = ButtonStyle.default,
  ) -> None:
    """
    Initialize a switch button with its current enabled state

    Args:
        text (str): Visible label on the button
        enabled (bool): Current toggle state
        data (str): Optional callback payload or extra metadata
        key (str): Disambiguation key used in identifier generation
        style (ButtonStyle): Visual style variant for the button
    """
    self._enabled = enabled
    super().__init__(
      text = text,
      data = data,
      key = key,
      style = style,
    )

  @property
  def enabled(self) -> bool:
    """
    Return whether the switch is currently enabled
    """
    return self._enabled

class BreakButtonNode(ButtonNode):
  """
  Sentinel button node used to force a new keyboard row
  """
  row_break_str = "!break!"

  def __init__(self) -> None:
    """
    Initialize a row-break sentinel node
    """
    super().__init__(text = BreakButtonNode.row_break_str)

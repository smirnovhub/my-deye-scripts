import inspect
import secrets
import telebot

from enum import Enum
from typing import Any, Awaitable, Callable, Dict, List, Optional, Union
from abc import ABC, abstractmethod

from common.utils.app_logger import AppLogger
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

ButtonHandler = Union[
  Callable[[TelebotPageNavigator], Awaitable[Any]],
  Callable[[TelebotPageNavigator, ButtonNode], Awaitable[Any]],
]

class TelebotNavigationPage(ABC):
  """
  Abstract base class representing a single UI page in the telegram bot navigation system.
  Each page manages its own buttons and click handlers.
  """

  # Global session key to invalidate and disable inline buttons created during previous bot runs
  _global_session_key = secrets.randbits(32)

  def __init__(
    self,
    logger: AppLogger,
  ) -> None:
    """
    Initializes the page and its internal button handler storage.
    """
    self._logger = logger
    self._buttons: List[ButtonNode] = []
    self._button_handlers: Dict[str, ButtonHandler] = {}

  @property
  @abstractmethod
  def page_type(self) -> Enum:
    """
    Returns the unique identifier for the page type.

    Returns:
        Enum: The enumeration value identifying this page.
    """
    pass

  @property
  @abstractmethod
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    """
    Return the rendered page content as HTML text or a rich message
    """
    pass

  @property
  def need_user_input(self) -> bool:
    """
    Indicate whether the page expects free-form text input from the user
    """
    return False

  @property
  def resend_message_on_user_input(self) -> bool:
    """
    Indicate whether the page message should be resent after user input
    """
    return True

  @property
  def buttons(self) -> List[ButtonNode]:
    """
    Returns the list of buttons to be displayed on this page.

    Returns:
        List[ButtonNode]: A list of button configurations.
    """
    return self._buttons

  async def on_navigate(
    self,
    navigator: TelebotPageNavigator,
    **kwargs: Any,
  ) -> None:
    """
    Optional hook to pass data into the page before rendering.
    Can be overridden in subclasses to initialize state.

    Args:
        navigator (TelebotPageNavigator): The navigator instance managing this page
        **kwargs: Any: Arbitrary keyword arguments passed during navigation.
    """
    pass

  @abstractmethod
  def create_buttons(self) -> None:
    """
    Creates buttons for the page.
    """
    pass

  async def update(self) -> None:
    """
    Updates state of the page.
    """
    pass

  async def handle_click(
    self,
    navigator: TelebotPageNavigator,
    button_id: str,
  ) -> None:
    """
    Finds the button by ID and triggers the click event.

    Args:
        navigator (TelebotPageNavigator): The navigator instance managing this page.
        button_id (str): The unique ID of the clicked button
    """
    for button in self.buttons:
      if button.id == button_id:
        self._logger.info(f"Page {self.page_type}: button clicked, id '{button.id}', "
                          f"text = '{button.text}', data = '{button.data}'")
        await self.on_button_clicked(navigator, button)
        break
    else:
      self._logger.warning(f"Page {self.page_type}: button with id '{button_id}' not found")

  async def on_button_clicked(
    self,
    navigator: TelebotPageNavigator,
    button: ButtonNode,
  ) -> None:
    """
    Executes the registered handler for the specific button.
    Supports handlers with (navigator) or (navigator, button) signatures.

    Args:
        navigator (TelebotPageNavigator): The current navigator instance.
        button (ButtonNode): The button that was clicked.
    """
    handler = self._button_handlers.get(button.id)
    if not handler:
      return

    # Check the handler signature to provide flexible callback arguments
    signature = inspect.signature(handler)
    params = list(signature.parameters.values())

    # Logic to decide how many arguments to pass
    if len(params) == 1:
      # Handler expects only one argument (navigator)
      await handler(navigator) # type: ignore
    elif len(params) == 2:
      # Handler expects two arguments (navigator and button)
      await handler(navigator, button) # type: ignore
    else:
      raise ValueError(f"Unsupported argument count for button {button.text} on page {self.page_type}")

  async def on_user_input(self, navigator: TelebotPageNavigator, text: str) -> None:
    """
    Handle free-form text submitted by the user while this page is active

    Args:
        navigator (TelebotPageNavigator): The current navigator instance
        text (str): Text entered by the user
    """
    pass

  async def on_websocket_update(
    self,
    navigator: TelebotPageNavigator,
    data: Dict[str, Any],
  ) -> None:
    """
    Handle an incoming WebSocket payload for the active page

    Args:
        navigator (TelebotPageNavigator): The current navigator instance
        data (Dict[str, Any]): Decoded JSON update payload
    """
    pass

  async def on_start(self) -> None:
    """
    Run page-level initialization when navigation starts
    """
    pass

  async def on_stop(self) -> None:
    """
    Run page-level cleanup when navigation stops
    """
    pass

  async def on_auto_update(self, navigator: TelebotPageNavigator) -> None:
    """
    Run periodic background refresh for the active page

    Args:
        navigator (TelebotPageNavigator): The current navigator instance
    """
    pass

  def register_button(
    self,
    button: ButtonNode,
    handler: Optional[ButtonHandler] = None,
  ) -> None:
    """
    Register a button and its optional click handler on this page

    Args:
        button (ButtonNode): Button node to add to the page
        handler (Optional[ButtonHandler]): Async callback invoked when the button is clicked
    """
    page_key = f":{self.page_type}:{TelebotNavigationPage._global_session_key}"

    if page_key in button.key:
      self.clear_buttons()
      raise ValueError(f"Button was already used on page {self.page_type} {button.__class__.__name__} "
                       f"(id: '{button.id}', text: '{button.text}', data: '{button.data}', key: '{button.key}')")

    button.set_key(f"{button.key}{page_key}")

    if handler is not None:
      self._register_button_handler(button, handler)

    self._buttons.append(button)

  def _register_button_handler(self, button: ButtonNode, handler: ButtonHandler) -> None:
    """
    Maps a button to a specific function to be called when clicked.

    Args:
        button (ButtonNode): The button to register.
        handler (ButtonHandler): The function to execute.
    """
    if button.id in self._button_handlers:
      self.clear_buttons()
      raise ValueError(f"Duplicated button handler detected on page {self.page_type} {button.__class__.__name__} "
                       f"(id: '{button.id}', text: '{button.text}', data: '{button.data}', key: '{button.key}')")

    self._button_handlers[button.id] = handler

  def clear_buttons(self) -> None:
    """
    Removes all registered buttons and handlers from the page.
    """
    self._buttons.clear()
    self._button_handlers.clear()

  def get_goodbye_message(self) -> Union[str, telebot.types.InputRichMessage]:
    """
    Returns a message to be shown when the navigation session is closed.

    Returns:
        str: The closing message text.
    """
    return ""

  def get_stop_by_command_message(self, command: str) -> Union[str, telebot.types.InputRichMessage]:
    """
    Return a message to display when navigation stops due to a command

    Args:
        command (str): Triggering bot command

    Returns:
        Union[str, telebot.types.InputRichMessage]: Closing message content
    """
    return ""

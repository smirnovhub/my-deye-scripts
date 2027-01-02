import telebot
import asyncio
import websockets
import json

from datetime import timedelta
from enum import Enum
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Type, Union, cast, Callable, Awaitable

from telebot.async_telebot import AsyncTeleBot
from telebot.asyncio_handler_backends import BaseMiddleware

from common.utils.async_rlock import AsyncRLock
from deye_telebot.src.di.context.navigator_context import NavigatorContext
from deye_telebot.src.telebot_utils import TelebotUtils

if TYPE_CHECKING:
  from deye_telebot.src.navigator.telebot_navigation_page import TelebotNavigationPage

class CallbackCommandMiddleware(BaseMiddleware):
  """Middleware to intercept command-like callback queries and route them to the active navigator instance."""
  def __init__(self, navigator_cls: Type["TelebotPageNavigator"]) -> None:
    """
    Initialize the middleware for the given navigator class

    Args:
        navigator_cls (Type[TelebotPageNavigator]): Navigator class holding active chat instances
    """
    super().__init__()
    self.update_types = ["callback_query"]
    self._navigator_cls = navigator_cls

  async def pre_process(self, message: Any, data: Any) -> None:
    """
    Intercept command callback queries and notify the active navigator for the chat

    Args:
        message (Any): Incoming Telegram callback query
        data (Any): Middleware context data dictionary
    """
    if not isinstance(message, telebot.types.CallbackQuery):
      raise TypeError(f"Message type should be {telebot.types.CallbackQuery.__name__}")

    if not message.data or not message.message:
      return

    button = TelebotUtils.get_inline_button_by_data(cast(telebot.types.Message, message.message), message.data)
    if not button or not button.callback_data or not button.callback_data.startswith("/"):
      return

    chat_id = message.message.chat.id
    instance = self._navigator_cls._instances.get(chat_id)

    if instance:
      await instance._on_command_button_clicked(button.callback_data)

  async def post_process(self, message: Any, data: Any, exception: Any) -> None:
    """
    Handle post-processing after callback query execution

    Args:
        message (Any): Incoming Telegram callback query
        data (Any): Middleware context data dictionary
        exception (Any): Exception raised during processing, if any
    """
    pass

class TelebotPageNavigator:
  """
  Manager class that handles navigation between different pages in a Telegram bot.
  Maintains session state, instances mapped by chat_id, and global callback routing with native async support.
  """
  _navigator_data_prefix = "_nav_"
  _instances: Dict[int, "TelebotPageNavigator"] = {}
  _handlers_registered: bool = False
  _start_lock = asyncio.Lock()

  def __init__(
    self,
    context: NavigatorContext,
  ) -> None:
    """
    Initializes the navigator and registers global handlers if not already done.

    Args:
        bot (AsyncTeleBot): The Telegram bot instance
    """
    self._bot = context.bot
    self._logger = context.logger
    self._async_step_manager = context.async_step_manager
    self._chat_id: Optional[int] = None
    self._message: Optional[telebot.types.Message] = None
    self._pages: Dict[Enum, TelebotNavigationPage] = {}
    self._current_page: Optional[TelebotNavigationPage] = None
    self._main_page: Optional[TelebotNavigationPage] = None
    self._markup: Optional[telebot.types.InlineKeyboardMarkup] = None
    self._tasks: List[asyncio.Task] = []
    self._async_lock = AsyncRLock()

    if not TelebotPageNavigator._handlers_registered:
      TelebotPageNavigator._register_handlers(self._bot)
      TelebotPageNavigator._handlers_registered = True

  def register_page(self, page: "TelebotNavigationPage") -> None:
    """
    Register a single navigation page by its page type

    Args:
        page (TelebotNavigationPage): Page instance to register
    """
    if page.page_type in self._pages:
      raise RuntimeError(f"Page {page.page_type.name} already registered")
    self._pages[page.page_type] = page

  @property
  def bot(self) -> AsyncTeleBot:
    """
    Return the Telegram bot instance used by the navigator
    """
    return self._bot

  @property
  def chat_id(self) -> Optional[int]:
    """
    Return the active Telegram chat ID for this session
    """
    return self._chat_id

  def register_pages(self, pages: List["TelebotNavigationPage"]) -> None:
    """
    Register multiple navigation pages

    Args:
        pages (List[TelebotNavigationPage]): Page instances to register
    """
    for page in pages:
      self.register_page(page)

  async def start(
    self,
    page: "TelebotNavigationPage",
    chat_id: int,
    initial_message: Optional[telebot.types.Message] = None,
    auto_update_period: Optional[timedelta] = None,
  ) -> telebot.types.Message:
    """
    Start a navigation session in a chat and render the initial page

    Args:
        page (TelebotNavigationPage): Initial main page for the session
        chat_id (int): Target Telegram chat ID
        initial_message (Optional[telebot.types.Message]): Existing message to edit in place if possible
        auto_update_period (Optional[timedelta]): Interval for periodic page auto-updates

    Returns:
        telebot.types.Message: Active navigation message in Telegram
    """
    # Retrieve and stop the previous navigator for this chat before registering the new one
    async with TelebotPageNavigator._start_lock:
      old_nav = TelebotPageNavigator._instances.get(chat_id)

      if old_nav and old_nav != self:
        try:
          await old_nav.stop()
        except Exception:
          self._logger.exception(f"Error stopping previous navigator for chat {chat_id}")

      TelebotPageNavigator._instances[chat_id] = self

    self._main_page = page
    self._current_page = page
    self._chat_id = chat_id

    async with self._async_lock:
      try:
        await page.on_start()
        await page.update()
        page.clear_buttons()
        page.create_buttons()
      except Exception:
        self._logger.exception("Navigation start error")
        raise

      keyboard = TelebotUtils.get_keyboard_for_buttons(
        buttons = page.buttons,
        data_prefix = TelebotPageNavigator._navigator_data_prefix,
      )

      self._markup = keyboard
      page_text = self._get_page_text(page)

      if initial_message is not None:
        self._message = initial_message
        try:
          if isinstance(page_text, telebot.types.InputRichMessage):
            await self._bot.edit_message_text(
              chat_id = self._chat_id,
              message_id = self._message.message_id,
              rich_message = page_text,
              reply_markup = keyboard,
            )
          else:
            await self._bot.edit_message_text(
              text = page_text,
              chat_id = self._chat_id,
              message_id = self._message.message_id,
              reply_markup = keyboard,
              parse_mode = "HTML",
            )
        except Exception as e:
          # Message may be non-editable (e.g. media/old/deleted), fallback to sending a new one
          if "message is not modified" not in str(e).lower():
            self._logger.warning(f"Failed to reuse message {initial_message.message_id}, sending new: {e}")
            self._message = await self._send_start_message(page_text, keyboard)
      else:
        self._message = await self._send_start_message(page_text, keyboard)

      self._async_step_manager.clear_step_handler_by_chat_id(self._chat_id)
      self._async_step_manager.register_next_step_handler(
        self._message,
        self._next_step_handler,
        self._message,
      )

      if auto_update_period is not None:
        self._start_auto_update_loop(auto_update_period)

    return self._message

  async def _send_start_message(
    self,
    page_text: Union[str, telebot.types.InputRichMessage],
    keyboard: Any,
  ) -> telebot.types.Message:
    """
    Send the initial navigation message to the active chat

    Args:
        page_text (Union[str, telebot.types.InputRichMessage]): Rendered page content
        keyboard (Any): Inline keyboard markup for the message

    Returns:
        telebot.types.Message: Sent Telegram message
    """
    if self._chat_id is None:
      raise RuntimeError("Navigation has not started yet")

    if isinstance(page_text, telebot.types.InputRichMessage):
      return await self._bot.send_rich_message(
        chat_id = self._chat_id,
        rich_message = page_text,
        reply_markup = keyboard,
      )

    return await self._bot.send_message(
      chat_id = self._chat_id,
      text = page_text,
      reply_markup = keyboard,
      parse_mode = "HTML",
    )

  async def navigate(
    self,
    page_type: Enum,
    **kwargs: Any,
  ) -> None:
    """
    Switch to a registered page, run its navigation hook, and refresh the message

    Args:
        page_type (Enum): Target page identifier
        **kwargs: Additional arguments forwarded to `page.on_navigate`
    """
    async with self._async_lock:
      if not self._message or not self._chat_id:
        raise RuntimeError("Navigation has not started yet")

      if page_type not in self._pages:
        raise RuntimeError(f"Page {page_type.name} is not registered")

      page = self._pages[page_type]
      self._current_page = page

      try:
        await page.on_navigate(navigator = self, **kwargs)
      except Exception as e:
        self._logger.exception("Navigate error")
        await self.send_message_with_remove_with_delay(TelebotUtils.escape_html(str(e)))

      try:
        await self.update()
      except Exception as e:
        self._logger.exception("Navigate error")
        await self.send_message_with_remove_with_delay(TelebotUtils.escape_html(str(e)))

  async def update(self) -> None:
    """
    Refresh the current page state, rebuild its keyboard, and edit the active message
    """
    async with self._async_lock:
      if not self._message or not self._chat_id:
        raise RuntimeError("Navigation has not started yet")

      if not self._current_page:
        raise RuntimeError("No current page")

      try:
        await self._current_page.update()
      except Exception as e:
        self._logger.exception("Update error")
        await self.send_message_with_remove_with_delay(TelebotUtils.escape_html(str(e)))

      self._current_page.clear_buttons()

      try:
        self._current_page.create_buttons()
      except Exception as e:
        self._logger.exception("Update error")
        await self.send_message_with_remove_with_delay(TelebotUtils.escape_html(str(e)))

      keyboard = TelebotUtils.get_keyboard_for_buttons(
        buttons = self._current_page.buttons,
        data_prefix = TelebotPageNavigator._navigator_data_prefix,
      )

      self._markup = keyboard
      page_text = self._get_page_text(self._current_page)

      try:
        if isinstance(page_text, telebot.types.InputRichMessage):
          await self._bot.edit_message_text(
            chat_id = self._chat_id,
            message_id = self._message.message_id,
            rich_message = page_text,
            reply_markup = keyboard,
          )
        else:
          await self._bot.edit_message_text(
            text = page_text,
            chat_id = self._chat_id,
            message_id = self._message.message_id,
            reply_markup = keyboard,
            parse_mode = "HTML",
          )
      except Exception as e:
        await self._handle_message_error(e)

  async def add_delayed_action(
    self,
    delay: timedelta,
    action: Callable[[], Awaitable[Any]],
  ) -> None:
    """
    Schedules a delayed update or custom async action using the event loop.

    Args:
        delay (timedelta): Wait duration before executing the action
        action (Callable[[], Awaitable[Any]]): Async callback to run after the delay
    """
    async def delayed_task_wrapper() -> None:
      try:
        await asyncio.sleep(delay.total_seconds())
        await action()
      except asyncio.CancelledError:
        raise
      except Exception as e:
        self._logger.exception("Delayed task error")
        await self.send_message_with_remove_with_delay(TelebotUtils.escape_html(str(e)))

    task = asyncio.create_task(delayed_task_wrapper())

    self._tasks.append(task)

    def on_done(t: asyncio.Task) -> None:
      if t in self._tasks:
        self._tasks.remove(t)

    task.add_done_callback(on_done)

  async def send_message(self, text: str) -> telebot.types.Message:
    """
    Send an HTML-formatted message to the active navigation chat

    Args:
        text (str): Message body

    Returns:
        telebot.types.Message: Sent Telegram message
    """
    if self._chat_id is None:
      raise RuntimeError("Navigation has not started yet")

    return await self._bot.send_message(
      self._chat_id,
      text,
      parse_mode = "HTML",
    )

  async def send_message_with_remove_with_delay(
    self,
    text: str,
    delay: int = 5,
  ) -> None:
    """
    Send a temporary message to the active chat and delete it after a delay

    Args:
        text (str): Message body (truncated before sending)
        delay (int): Deletion delay in seconds
    """
    if self._chat_id is None:
      raise RuntimeError("Navigation has not started yet")

    sent = await self.send_message(text[:512])

    await TelebotUtils.remove_message_with_delay(
      bot = self._bot,
      chat_id = self._chat_id,
      message_id = sent.id,
      delay = delay,
    )

  def start_websocket_listener(self, uri: str) -> None:
    """
    Start a background WebSocket reconnect loop forwarding JSON updates to the active page

    Args:
        uri (str): WebSocket endpoint URI
    """
    async def instance_listener_worker() -> None:
      while True:
        try:
          async with websockets.connect(uri) as websocket:
            async for raw_message in websocket:
              try:
                data = json.loads(raw_message)
                await self._handle_server_update(data)
              except json.JSONDecodeError:
                self._logger.exception("Error parsing websocket update json")
              except Exception:
                self._logger.exception("Error handling websocket update")
        except asyncio.CancelledError:
          raise
        except Exception:
          self._logger.exception("WebSocket client error")
          await asyncio.sleep(5)

    task = asyncio.create_task(instance_listener_worker())
    self._tasks.append(task)

    def on_done(t: asyncio.Task) -> None:
      if t in self._tasks:
        self._tasks.remove(t)

    task.add_done_callback(on_done)

  def _start_auto_update_loop(self, auto_update_period: timedelta) -> None:
    """
    Start a background task that periodically invokes `on_auto_update` on the active page

    Args:
        auto_update_period (timedelta): Interval between periodic auto-updates
    """
    async def auto_update_worker() -> None:
      period_seconds = auto_update_period.total_seconds()

      while True:
        try:
          await asyncio.sleep(period_seconds)

          if not self._current_page:
            continue

          async with self._async_lock:
            self._logger.info(f"{self.__class__.__name__}: running async on_auto_update for "
                              f"page {self._current_page.page_type}")
            await self._current_page.on_auto_update(navigator = self)
        except asyncio.CancelledError:
          raise
        except Exception as e:
          self._logger.exception("Auto update error")
          await self.send_message_with_remove_with_delay(TelebotUtils.escape_html(str(e)))

    task = asyncio.create_task(auto_update_worker())
    self._tasks.append(task)

    def task_done(t: asyncio.Task) -> None:
      if t in self._tasks:
        self._tasks.remove(t)

    task.add_done_callback(task_done)

  def _get_page_text(self, page: "TelebotNavigationPage") -> Union[str, telebot.types.InputRichMessage]:
    """
    Read page text safely, falling back to a default title or escaped error text

    Args:
        page (TelebotNavigationPage): Page to read content from

    Returns:
        Union[str, telebot.types.InputRichMessage]: Page content or error fallback
    """
    try:
      return page.text if page.text else "Untitled"
    except Exception as e:
      self._logger.exception("Get page text error")
      return TelebotUtils.escape_html(str(e))

  async def _resend(self, text: str) -> telebot.types.Message:
    """
    Append user input note to the current message and resend the navigation message

    Args:
        text (str): User input appended to the previous message before resending

    Returns:
        telebot.types.Message: Newly sent navigation message
    """
    if not self._message or not self._chat_id or not self._current_page:
      raise RuntimeError("Navigation has not started yet")

    page_text = self._get_page_text(self._current_page)

    if isinstance(page_text, telebot.types.InputRichMessage):
      try:
        await self._bot.edit_message_text(
          chat_id = self._chat_id,
          message_id = self._message.message_id,
          rich_message = page_text,
        )
      except Exception as e:
        await self._handle_message_error(e)

      self._message = await self._bot.send_rich_message(
        chat_id = self._chat_id,
        rich_message = page_text,
        reply_markup = self._markup,
      )
    else:
      try:
        await self._bot.edit_message_text(
          text = f"{page_text} {text}",
          chat_id = self._chat_id,
          message_id = self._message.message_id,
          parse_mode = "HTML",
        )
      except Exception as ee:
        await self._handle_message_error(ee)

      self._message = await self._bot.send_message(
        chat_id = self._chat_id,
        text = page_text,
        reply_markup = self._markup,
        parse_mode = "HTML",
      )

    self._async_step_manager.clear_step_handler_by_chat_id(self._chat_id)
    self._async_step_manager.register_next_step_handler(
      self._message,
      self._next_step_handler,
      self._message,
    )

    return self._message

  async def stop(
    self,
    text: Optional[Union[str, telebot.types.InputRichMessage]] = None,
    delete_message: bool = False,
  ) -> None:
    """
    Stop background tasks, close the active page, and finalize or delete the message

    Args:
        text (Optional[Union[str, telebot.types.InputRichMessage]]): Final text to replace the message with
        delete_message (bool): Delete the navigation message instead of editing it
    """
    tasks_to_cancel = list(self._tasks)
    self._tasks.clear()

    for task in tasks_to_cancel:
      if not task.done():
        task.cancel()

    if self._chat_id is not None:
      if TelebotPageNavigator._instances.get(self._chat_id) == self:
        del TelebotPageNavigator._instances[self._chat_id]
      self._async_step_manager.clear_step_handler_by_chat_id(self._chat_id)

    async with self._async_lock:
      if self._current_page:
        await self._current_page.on_stop()

    async def execute_message_action(
      bot: AsyncTeleBot,
      chat_id: int,
      message_id: int,
      delete_message: bool,
      text: Optional[Union[str, telebot.types.InputRichMessage]],
    ) -> None:
      """Execute message modification or deletion action."""
      try:
        if delete_message:
          await bot.delete_message(
            chat_id = chat_id,
            message_id = message_id,
          )
        elif isinstance(text, str) and text:
          await bot.edit_message_text(
            text,
            chat_id = chat_id,
            message_id = message_id,
            reply_markup = None,
            parse_mode = "HTML",
          )
        elif isinstance(text, telebot.types.InputRichMessage):
          await bot.edit_message_text(
            chat_id = chat_id,
            message_id = message_id,
            rich_message = text,
            reply_markup = None,
          )
        else:
          await bot.edit_message_reply_markup(
            chat_id = chat_id,
            message_id = message_id,
            reply_markup = None,
          )
      except Exception as e:
        await self._handle_message_error(e)

    # Run in background task passing all parameters explicitly
    if self._message is not None and self._chat_id is not None:
      asyncio.create_task(
        execute_message_action(
          bot = self._bot,
          chat_id = self._chat_id,
          message_id = self._message.message_id,
          delete_message = delete_message,
          text = text,
        ))

    self._chat_id = None
    self._message = None
    self._current_page = None
    self._main_page = None
    self._pages.clear()

  async def _handle_callback(self, button_id: str) -> None:
    """
    Dispatch a button click to the current page under the navigator lock

    Args:
        button_id (str): Identifier of the clicked button
    """
    async with self._async_lock:
      if not self._current_page:
        raise RuntimeError("No current page")

      try:
        await self._current_page.handle_click(
          navigator = self,
          button_id = button_id,
        )
      except Exception as e:
        self._logger.exception("Handle callback error")
        await self.send_message_with_remove_with_delay(TelebotUtils.escape_html(str(e)))

  async def _on_command_button_clicked(self, command: str) -> None:
    """
    Stop the navigation session when a command button is pressed

    Args:
        command (str): Command callback payload starting with '/'
    """
    if not self._current_page:
      raise RuntimeError("Navigation has not started yet")

    text = self._current_page.get_stop_by_command_message(command)
    await self.stop(text)

  async def _handle_server_update(self, data: Dict[str, Any]) -> None:
    """
    Forward a WebSocket update to the active page under the navigator lock

    Args:
        data (Dict[str, Any]): Decoded JSON update payload
    """
    async with self._async_lock:
      if not self._current_page:
        return

      try:
        self._logger.info(f"Websocket update received for page {self._current_page.page_type}: {data}")
        await self._current_page.on_websocket_update(navigator = self, data = data)
      except Exception as e:
        self._logger.exception("Websocket update error")
        await self.send_message_with_remove_with_delay(TelebotUtils.escape_html(str(e)))

  @staticmethod
  def _register_handlers(bot: AsyncTeleBot) -> None:
    """
    Register the callback middleware and global navigation callback handler on the bot

    Args:
        bot (AsyncTeleBot): Target Telegram bot instance
    """
    bot.setup_middleware(CallbackCommandMiddleware(TelebotPageNavigator))

    @bot.callback_query_handler(func = TelebotUtils.make_prefix_filter(TelebotPageNavigator._navigator_data_prefix))
    async def _global_nav_handler(call: telebot.types.CallbackQuery) -> None:
      if not call.data or not call.message:
        return

      # Run callback answering in the background to avoid blocking execution
      asyncio.create_task(bot.answer_callback_query(call.id))

      button_id = call.data[len(TelebotPageNavigator._navigator_data_prefix):]
      chat_id = call.message.chat.id

      instance = TelebotPageNavigator._instances.get(chat_id)
      if instance:
        await instance._handle_callback(button_id = button_id)

  async def _next_step_handler(
    self,
    message: telebot.types.Message,
    sent_message: telebot.types.Message,
  ) -> None:
    """
    Route follow-up messages to command forwarding or active page user-input handling

    Args:
        message (telebot.types.Message): Incoming user message
        sent_message (telebot.types.Message): Navigation message bound to the step handler
    """
    # Cache references locally to prevent race conditions during await points
    main_page = self._main_page
    current_page = self._current_page

    if not main_page or not current_page:
      raise RuntimeError("Navigation has not started yet")

    if await TelebotUtils.forward_next(self._bot, message):
      text = current_page.get_goodbye_message() or main_page.get_goodbye_message()
      await self.stop(text)
    else:
      self._async_step_manager.register_next_step_handler(
        sent_message,
        self._next_step_handler,
        sent_message,
      )

      if message.text and current_page.need_user_input:
        try:
          async with self._async_lock:
            if current_page.resend_message_on_user_input:
              await self._resend(message.text)
              await asyncio.sleep(0.5)

            self._logger.info(f"{self.__class__.__name__}: running async handler for user input "
                              f"page {current_page.page_type}")
            await current_page.on_user_input(self, message.text)

        except Exception as e:
          self._logger.exception("Next ster handler error")
          await self.send_message_with_remove_with_delay(TelebotUtils.escape_html(str(e)))

  async def _handle_message_error(self, e: Exception) -> None:
    """Logs message editing errors, ignoring harmless 'message is not modified' exceptions."""
    if "message is not modified" not in str(e).lower():
      self._logger.error(f"Failed to edit message: {e}", exc_info = e)
      await self.send_message_with_remove_with_delay(f"Failed to edit message: {TelebotUtils.escape_html(str(e))}")

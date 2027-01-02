import telebot

from typing import List

from deye_telebot.src.di.menu.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler import TelebotMenuItemHandler
from deye_telebot.src.telebot_utils import TelebotUtils
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotMenuUnknownCommandHandler(TelebotMenuItemHandler):
  def __init__(
    self,
    context: TelebotMenuContext,
  ) -> None:
    super().__init__(context)

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.unknown_command_echo

  def get_commands(self) -> List[telebot.types.BotCommand]:
    return []

  def register_handlers(self) -> None:
    @self.bot.message_handler(func = TelebotUtils.make_prefix_filter("/"))
    async def handle(message: telebot.types.Message) -> None:
      if not await self.is_authorized(message):
        return

      if message.text:
        await self.bot.send_message(
          message.chat.id,
          f"Unknown command: /\u200B{message.text.strip('/')}",
        )

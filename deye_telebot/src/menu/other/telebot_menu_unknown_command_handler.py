import telebot

from telebot.async_telebot import AsyncTeleBot

from typing import List

from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotMenuUnknownCommandHandler(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    bot: AsyncTeleBot,
  ) -> None:
    super().__init__(bot)

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.unknown_command_echo

  async def process_message(self, message: telebot.types.Message) -> None:
    raise NotImplementedError("Method is not implemented")

  def get_commands(self) -> List[telebot.types.BotCommand]:
    return []

  def register_handlers(self) -> None:
    @self.bot.message_handler(func = TelebotUtils.make_prefix_filter("/"))
    async def handle(message: telebot.types.Message) -> None:
      if not await self.is_authorized(message):
        return

      if message.text:
        await self.bot.send_message(message.chat.id, f"Unknown command: /\u200B{message.text.strip('/')}")

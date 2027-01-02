import telebot

from deye.src.registers.deye_registers_holder_async import DeyeRegistersHolderAsync
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.telebot_deye_helper import TelebotDeyeHelper
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync

class TelebotMenuCache(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
  ) -> None:
    super().__init__(context)
    self.deye_loggers = context.deye_loggers

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.cache

  async def process_message(self, message: telebot.types.Message) -> None:
    # should be local to avoid issues with locks
    holder = DeyeRegistersHolderAsync(
      loggers = self.deye_loggers.loggers,
      register_creator = None,
      **TelebotDeyeHelper.holder_kwargs,
    )

    try:
      rates = await holder.get_cache_hit_rates()
    except Exception as e:
      await self.bot.send_message(
        message.chat.id,
        str(e),
      )
      return

    result = ""
    for inverter, rate in rates.items():
      result += f"<b>Inverter: {inverter}</b>"
      result += "<pre>"
      result += f"Got from cache : {rate.got_from_cache_count}\n"
      result += f"Total count    : {rate.total_count}\n"
      result += f"Cache hit rate : {rate.cache_hit_rate_percent}%\n"
      result += "</pre>"

    await self.bot.send_message(
      message.chat.id,
      result,
      parse_mode = "HTML",
    )

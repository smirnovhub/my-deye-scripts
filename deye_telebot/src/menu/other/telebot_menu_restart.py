import telebot

from common.utils.common_utils import CommonUtils
from deye_telebot.src.choices.countdown_with_cancel import CountdownWithCancel
from deye_telebot.src.choices.telebot_user_choices import UserChoices
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotMenuRestart(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
    countdown: CountdownWithCancel,
    user_choices: UserChoices,
  ) -> None:
    super().__init__(context)
    self._countdown = countdown
    self._user_choices = user_choices

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.restart

  async def process_message(self, message: telebot.types.Message) -> None:
    result = await self._user_choices.ask_confirmation(
      message.chat.id,
      "<b>Warning!</b> Bot process will be killed "
      "and will <b>not</b> restart automatically if you didn't configure it "
      "for automatic restart. <b>Do you really want to kill bot process?</b>",
    )

    if not result:
      await self.bot.send_message(message.chat.id, "Restart cancelled")
      return

    result = await self._countdown.show_countdown(
      chat_id = message.chat.id,
      text = "Will restart in: ",
      seconds = 5,
    )

    if result:
      await self.bot.send_message(
        message.chat.id,
        f"{CommonUtils.clock_face_one_oclock} Restarting telebot...",
      )
      await TelebotUtils.stop_bot()
    else:
      await self.bot.send_message(
        message.chat.id,
        "Restart cancelled",
      )

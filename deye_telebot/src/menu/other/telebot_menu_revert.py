import re
import telebot

from typing import List

from common.utils.common_utils import CommonUtils
from common.utils.git_helper_async import GitHelperAsync
from deye_telebot.src.choices.countdown_with_cancel import CountdownWithCancel
from deye_telebot.src.choices.telebot_advanced_choice import AdvancedChoice
from deye_telebot.src.choices.telebot_user_choices import UserChoices
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.telebot_utils import TelebotUtils

class TelebotMenuRevert(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
    git_helper: GitHelperAsync,
    countdown: CountdownWithCancel,
    advanced_choice: AdvancedChoice,
    user_choices: UserChoices,
  ) -> None:
    super().__init__(context)
    self._git_helper = git_helper
    self._countdown = countdown
    self._advanced_choice = advanced_choice
    self._user_choices = user_choices

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.revert

  async def process_message(self, message: telebot.types.Message) -> None:
    if message.text is None:
      raise ValueError("message.text is None")

    if not await self._remote_update_checker.is_on_branch():
      await self.bot.send_message(
        message.chat.id,
        "Unable to revert: the repository is not currently on a branch",
      )
      return

    try:
      branch_name = await self._git_helper.get_current_branch_name()
      if not await self._git_helper.is_repository_up_to_date():
        last_commit = await self._git_helper.get_last_commit_hash_and_comment()
        last_commit = last_commit.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        await self.bot.send_message(
          message.chat.id,
          "Can't revert because repository is not up to date. "
          "Pls run <b>/update</b> and then try again. "
          f"You are currently on branch '{branch_name}':\n<b>{last_commit}</b>",
          parse_mode = "HTML",
        )
        await self._local_update_checker.check_for_local_updates(self.bot, message.chat.id, force = True)
        return
    except Exception as e:
      await self.bot.send_message(
        message.chat.id,
        str(e),
      )
      return

    pos = message.text.find(" ")
    if pos != -1:
      commit_hash = re.sub(r"[^0-9a-f]", "", message.text[pos + 1:])
      if len(commit_hash) >= 32:
        await self._do_revert(message.chat.id, commit_hash)
        return

    try:
      last_commits = await self._git_helper.get_last_commits()
    except Exception as e:
      await self.bot.send_message(
        message.chat.id,
        str(e),
      )
      return

    options: List[ButtonNode] = [
      ButtonNode(text = item, data = f"/revert {hash}") for item, hash in last_commits.items()
    ]

    if not last_commits:
      await self.bot.send_message(
        message.chat.id,
        "No commits found",
      )
      return

    await self._advanced_choice.ask_advanced_choice(
      chat_id = message.chat.id,
      text = (f"You are currently on branch '{branch_name}'.\n"
              "Enter commit hash to revert to:"),
      options = options,
      max_per_row = 1,
      edit_message_with_user_selection = True,
    )

  async def _do_revert(self, chat_id: int, commit_hash: str) -> None:
    try:
      await self._git_helper.stash_clear()

      short_hash = await self._git_helper.get_last_commit_short_hash()
      if commit_hash.startswith(short_hash):
        await self.bot.send_message(chat_id, f"You are already on {short_hash}")
        return

      await self._git_helper.stash_push()
      result = await self._git_helper.revert_to_revision(commit_hash)
      await self._git_helper.submodule_update()
      await self._git_helper.stash_pop()
    except Exception as e:
      await self.bot.send_message(
        chat_id,
        f"{e}: trying to reset to HEAD and then stash pop again...",
      )
      try:
        await self._git_helper.revert_to_revision("HEAD")
        await self._git_helper.pull()
        await self._git_helper.submodule_update()
        await self._git_helper.stash_pop()

        await self.bot.send_message(
          chat_id,
          "All changes rolled back to the latest commit. "
          "Try to revert to another commit without conflicting changes",
        )
      except Exception as ee:
        await self.bot.send_message(
          chat_id,
          str(ee),
        )
      return

    await self.bot.send_message(chat_id, result)

    res = await self._user_choices.ask_confirmation(
      chat_id,
      "Revert completed. For the changes to take effect, need to restart the bot. "
      "<b>Do you want to restart it now?</b>",
    )

    if not res:
      await self.bot.send_message(chat_id, "Restart cancelled")
      return

    res = await self._countdown.show_countdown(
      chat_id = chat_id,
      text = "Will restart in: ",
      seconds = 5,
    )

    if res:
      await self.bot.send_message(
        chat_id,
        f"{CommonUtils.clock_face_one_oclock} Restarting telebot...",
      )
      await TelebotUtils.stop_bot()
    else:
      await self.bot.send_message(
        chat_id,
        "Restart cancelled",
      )

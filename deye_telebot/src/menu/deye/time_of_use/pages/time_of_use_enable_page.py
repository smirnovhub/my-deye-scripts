import copy
import telebot

from enum import Enum
from typing import Union

from common.utils.app_logger import AppLogger
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_page_type import TimeOfUsePageType
from deye_telebot.src.menu.deye.time_of_use.time_of_use_data_holder import TimeOfUseDataHolder
from deye_telebot.src.menu.deye.time_of_use.time_of_use_helper import TimeOfUseHelper
from deye_telebot.src.navigator.buttons.telebot_buttons import BreakButtonNode
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.navigator.telebot_navigation_page import TelebotNavigationPage
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator
from deye_telebot.src.telebot_utils import TelebotUtils

class TimeOfUseEnablePage(TelebotNavigationPage):
  def __init__(
    self,
    logger: AppLogger,
    tou_data_holder: TimeOfUseDataHolder,
    deye_loggers: DeyeLoggers,
  ) -> None:
    super().__init__(logger)
    self._tou_data_holder = tou_data_holder
    self._deye_loggers = deye_loggers

  @property
  def page_type(self) -> Enum:
    return TimeOfUsePageType.enable

  @property
  def text(self) -> Union[str, telebot.types.InputRichMessage]:
    return "Time of Use is disabled"

  def create_buttons(self) -> None:
    self.register_button(ButtonNode("Enable Time of Use?"))
    self.register_button(BreakButtonNode())
    self.register_button(ButtonNode("Yes"), self._handle_yes)
    self.register_button(ButtonNode("No"), self._handle_no)

  async def _handle_yes(self, navigator: TelebotPageNavigator) -> None:
    # Enable Time of Use
    self._tou_data_holder.tou_data.week.enabled = True

    # Don't write unnecessary data
    data = copy.deepcopy(self._tou_data_holder.tou_data)
    data.charges.values.clear()
    data.times.values.clear()
    data.powers.values.clear()
    data.socs.values.clear()

    try:
      await TimeOfUseHelper.write_time_of_use(
        tou_data = data,
        deye_loggers = self._deye_loggers,
      )

      tou_registers = await TimeOfUseHelper.read_time_of_use(self._deye_loggers)
      tou_data = TimeOfUseHelper.get_time_of_use_data(tou_registers)
      self._tou_data_holder.actualize(tou_data)
    except Exception as e:
      await navigator.stop(TelebotUtils.escape_html(str(e)))
    else:
      await navigator.navigate(TimeOfUsePageType.main)

  async def _handle_no(self, navigator: TelebotPageNavigator) -> None:
    await navigator.stop("Time of Use is disabled")

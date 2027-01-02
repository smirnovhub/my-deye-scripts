import telebot

from deye_telebot.src.di.context.navigator_context import NavigatorContext
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_edit_page import TimeOfUseEditPage
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_enable_page import TimeOfUseEnablePage
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_hours_page import TimeOfUseHoursPage
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_main_page import TimeOfUseMainPage
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_minutes_page import TimeOfUseMinutesPage
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_page_type import TimeOfUsePageType
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_powers_page import TimeOfUsePowersPage
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_socs_page import TimeOfUseSocsPage
from deye_telebot.src.menu.deye.time_of_use.pages.time_of_use_undo_page import TimeOfUseUndoPage
from deye_telebot.src.menu.deye.time_of_use.time_of_use_data_holder import TimeOfUseDataHolder
from deye_telebot.src.menu.deye.time_of_use.time_of_use_helper import TimeOfUseHelper
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.navigator.telebot_page_navigator import TelebotPageNavigator

class TelebotMenuTimeOfUse(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
    navigator_context: NavigatorContext,
  ) -> None:
    super().__init__(context)
    self._deye_loggers = context.deye_loggers
    self._navigator_context = navigator_context

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.deye_time_of_use

  async def process_message(self, message: telebot.types.Message) -> None:
    tou_registers = await TimeOfUseHelper.read_time_of_use(self._deye_loggers)
    tou_data = TimeOfUseHelper.get_time_of_use_data(tou_registers)

    battery_low_batt_soc_register = tou_registers.battery_low_batt_soc_register

    navigator = TelebotPageNavigator(context = self._navigator_context)

    tou_data_holder = TimeOfUseDataHolder(tou_data)

    enable_page = TimeOfUseEnablePage(
      logger = self.logger,
      tou_data_holder = tou_data_holder,
      deye_loggers = self._deye_loggers,
    )

    main_page = TimeOfUseMainPage(
      logger = self.logger,
      tou_data_holder = tou_data_holder,
      deye_loggers = self._deye_loggers,
    )

    navigator.register_pages([
      enable_page,
      main_page,
      TimeOfUseEditPage(
        logger = self.logger,
        tou_data_holder = tou_data_holder,
        deye_loggers = self._deye_loggers,
      ),
      TimeOfUseHoursPage(
        logger = self.logger,
        title = "Start hour:",
        tou_data_holder = tou_data_holder,
        page_type = TimeOfUsePageType.start_hours,
        next_page_type = TimeOfUsePageType.start_minutes,
      ),
      TimeOfUseMinutesPage(
        logger = self.logger,
        title = "Start minute:",
        tou_data_holder = tou_data_holder,
        page_type = TimeOfUsePageType.start_minutes,
        prev_page_type = TimeOfUsePageType.start_hours,
      ),
      TimeOfUseHoursPage(
        logger = self.logger,
        title = "End hour:",
        tou_data_holder = tou_data_holder,
        page_type = TimeOfUsePageType.end_hours,
        next_page_type = TimeOfUsePageType.end_minutes,
      ),
      TimeOfUseMinutesPage(
        logger = self.logger,
        title = "End minute:",
        tou_data_holder = tou_data_holder,
        page_type = TimeOfUsePageType.end_minutes,
        prev_page_type = TimeOfUsePageType.end_hours,
      ),
      TimeOfUsePowersPage(
        logger = self.logger,
        tou_data_holder = tou_data_holder,
      ),
      TimeOfUseSocsPage(
        logger = self.logger,
        tou_data_holder = tou_data_holder,
        minimum_soc = battery_low_batt_soc_register.value - 1,
      ),
      TimeOfUseUndoPage(
        logger = self.logger,
        tou_data_holder = tou_data_holder,
        deye_loggers = self._deye_loggers,
      ),
    ])

    if tou_data.week.enabled:
      await navigator.start(
        page = main_page,
        chat_id = message.chat.id,
      )
    else:
      await navigator.start(
        page = enable_page,
        chat_id = message.chat.id,
      )

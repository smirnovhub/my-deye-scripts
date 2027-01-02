from typing import List, Type

from dishka import Provider, Scope, provide_all

from deye_telebot.src.menu.telebot_menu_item_handler import TelebotMenuItemHandler

EXTENDED_MENU_ITEMS: List[Type[TelebotMenuItemHandler]] = []

class ExtendedMenuProvider(Provider):
  scope = Scope.APP

  handlers = provide_all(*EXTENDED_MENU_ITEMS)

from typing import List, Type
from dataclasses import dataclass

from deye_telebot.src.test.telebot_base_test_module import TelebotBaseTestModule

@dataclass(frozen = True)
class TelebotTestModules:
  modules: List[TelebotBaseTestModule]
  modules_types: List[Type[TelebotBaseTestModule]]

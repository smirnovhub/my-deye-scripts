from enum import Enum, auto

class DeyeSystemType(Enum):
  """
  Inverter topology filter used to determine menu item visibility
  """
  none = auto()
  any = auto()
  single_inverter = auto()
  multi_inverter = auto()

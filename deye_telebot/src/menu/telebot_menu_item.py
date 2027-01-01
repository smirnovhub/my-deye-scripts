from enum import Enum

from deye.src.deye_system_type import DeyeSystemType

class TelebotMenuItem(Enum):
  """
  Enum of Telegram bot menu items with command templates, descriptions, and system filters
  """
  _command: str
  _description: str
  _system_type: DeyeSystemType

  start = ("start", "Start")
  restart = ("restart", "Restart bot", DeyeSystemType.none)
  revert = ("revert", "Revert bot", DeyeSystemType.none)
  update = ("update", "Update bot", DeyeSystemType.none)
  cache = ("cache", "Cache info", DeyeSystemType.none)
  test = ("test", "Run tests", DeyeSystemType.none)

  # if you want to see all commands in Telegram menu,
  # remove system_type parameter or replace it to DeyeSystemType.any
  deye_all_info = ("{0}_info", "{0} info", DeyeSystemType.multi_inverter)
  deye_master_info = ("{0}_info", "{0} info", DeyeSystemType.single_inverter)
  deye_slave_info = ("{0}_info", "{0} info", DeyeSystemType.none)
  deye_all_today_stat = ("{0}_today_stat", "{0} today stat", DeyeSystemType.multi_inverter)
  deye_master_today_stat = ("{0}_today_stat", "{0} today stat", DeyeSystemType.single_inverter)
  deye_slave_today_stat = ("{0}_today_stat", "{0} today stat", DeyeSystemType.none)
  deye_all_total_stat = ("{0}_total_stat", "{0} total stat", DeyeSystemType.multi_inverter)
  deye_master_total_stat = ("{0}_total_stat", "{0} total stat", DeyeSystemType.single_inverter)
  deye_slave_total_stat = ("{0}_total_stat", "{0} total stat", DeyeSystemType.none)
  deye_all_settings = ("{0}_settings", "{0} settings", DeyeSystemType.none)
  deye_master_settings = ("{0}_settings", "{0} settings")
  deye_battery_forecast = ("forecast", "Battery forecast")
  deye_battery_forecast_by_percent = ("forecast_by_percent", "Battery forecast by percent", DeyeSystemType.none)
  deye_battery_forecast_by_time = ("forecast_by_time", "Battery forecast by time", DeyeSystemType.none)
  deye_sync_time = ("sync_time", "Sync inverter time")
  deye_time_of_use = ("time_of_use", "Time of Use")
  deye_battery_settings = ("battery_settings", "Battery settings")
  deye_graphs = ("graphs", "Graphs")
  docker = ("docker", "Docker info")

  deye_writable_registers = ("{0}", "{0}")

  unknown_command_echo = ("", "")

  @property
  def command(self) -> str:
    """
    Return the command name or format template for this menu item
    """
    return self._command

  @property
  def description(self) -> str:
    """
    Return the human-readable description or format template for this menu item
    """
    return self._description

  @property
  def system_type(self) -> DeyeSystemType:
    """
    Return the inverter system type filter for this menu item
    """
    return self._system_type

  def is_acceptable(self, system_type: DeyeSystemType) -> bool:
    """
    Check whether this menu item applies to the given system type

    Args:
        system_type (DeyeSystemType): Inverter system type to match against

    Returns:
        bool: True if the item is allowed for the system type, False otherwise
    """
    return self.system_type in (DeyeSystemType.any, system_type)

  def __new__(
    cls,
    command: str,
    description: str,
    system_type: DeyeSystemType = DeyeSystemType.any,
  ) -> "TelebotMenuItem":
    """
    Create an enum member with an auto-incremented value and metadata fields

    Args:
        command (str): Command name or format template
        description (str): Command description or format template
        system_type (DeyeSystemType): System type filter for the command

    Returns:
        TelebotMenuItem: Initialized enum member
    """
    obj = object.__new__(cls)
    obj._value_ = cls._next_value()
    obj._command = command
    obj._description = description
    obj._system_type = system_type
    return obj

  @classmethod
  def _next_value(cls) -> int:
    """
    Compute the next sequential integer value for a new enum member

    Returns:
        int: Next available enum value
    """
    # Collect all existing _value_ attributes of current enum members
    existing = [m._value_ for m in cls.__members__.values()]
    # Return the next integer value: one higher than the current maximum,
    # or 1 if there are no existing members yet
    return max(existing, default = 0) + 1

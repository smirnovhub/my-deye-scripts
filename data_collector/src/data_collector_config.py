import sys
import logging

from typing import List
from datetime import timedelta

from common.utils.env_var import EnvVar
from common.utils.env_vars import EnvVars

class DataCollectorConfig:
  def __init__(self) -> None:
    self._data_collecting_interval_sec = EnvVar("DATA_COLLECTING_INTERVAL_SEC", "180", "Data collecting interval, sec")
    self._data_retention_days = EnvVar("DATA_RETENTION_DAYS", "30", "Data retention time, days")
    self._connection_lost_notify_after_minutes = EnvVar("CONN_LOST_NOTIFY_AFTER_MINUTES", "15",
                                                        "Notify about connection lost after, minutes")
    self._connection_lost_notify_interval_minutes = EnvVar("CONN_LOST_NOTIFY_INTERVAL_MINUTES", "30",
                                                           "Notify about connection lost interval, minutes")

    self._all_vars: List[EnvVar] = [
      EnvVars.DEYE_LOG_NAME,
      EnvVars.DEYE_DATA_COLLECTOR_DIR,
      EnvVars.DEYE_DATA_COLLECTOR_LOAD_POWER_RATIO,
      self._data_collecting_interval_sec,
      self._data_retention_days,
      self._connection_lost_notify_after_minutes,
      self._connection_lost_notify_interval_minutes,
    ]

  @property
  def LOG_NAME(self) -> str:
    return EnvVars.DEYE_LOG_NAME.value

  @property
  def DEYE_DATA_COLLECTOR_DIR(self) -> str:
    return EnvVars.DEYE_DATA_COLLECTOR_DIR.value

  @property
  def DEYE_DATA_COLLECTOR_LOAD_POWER_RATIO(self) -> float:
    return EnvVars.DEYE_DATA_COLLECTOR_LOAD_POWER_RATIO.as_float()

  @property
  def DATA_COLLECTING_INTERVAL(self) -> timedelta:
    value = self._data_collecting_interval_sec.as_int()
    if not (60 <= value <= 900):
      raise ValueError(f"{self._data_collecting_interval_sec.name} should be from 60 to 900 sec")
    return timedelta(seconds = value)

  @property
  def DATA_RETENTION_INTERVAL(self) -> timedelta:
    value = self._data_retention_days.as_int()
    if not (3 <= value <= 3650):
      raise ValueError(f"{self._data_retention_days.name} should be from 3 to 3650 days")
    return timedelta(days = value)

  @property
  def CONN_LOST_NOTIFY_AFTER(self) -> timedelta:
    value = self._connection_lost_notify_after_minutes.as_int()
    if not (10 <= value <= 720):
      raise ValueError(f"{self._connection_lost_notify_after_minutes.name} should be from 10 to 720 minutes")
    return timedelta(minutes = value)

  @property
  def CONN_LOST_NOTIFY_INTERVAL(self) -> timedelta:
    value = self._connection_lost_notify_interval_minutes.as_int()
    if not (10 <= value <= 720):
      raise ValueError(f"{self._connection_lost_notify_interval_minutes.name} should be from 10 to 720 minutes")
    return timedelta(minutes = value)

  def _get_max_var_length(self) -> int:
    return max((len(var.name) for var in self._all_vars), default = 0)

  def print_usage(self, logger: logging.Logger) -> None:
    logger.info("Available environment variables:")
    len = self._get_max_var_length()
    for var in self._all_vars:
      default_str = f" (default: {var.default})" if var.default else ""
      logger.info(f"  {var.name:<{len}} - {var.description}{default_str}")

  def print_config(self, logger: logging.Logger) -> None:
    len = self._get_max_var_length()
    for var in self._all_vars:
      val = "********" if "pass" in var.name.lower() else var.value
      logger.info(f"{var.name:<{len}} : {val}")

  def validate_or_exit(self, logger: logging.Logger) -> None:
    for var in self._all_vars:
      if not var.value:
        self.print_usage(logger)
        logger.error(f"  {var.name} can't be empty")
        sys.exit(1)

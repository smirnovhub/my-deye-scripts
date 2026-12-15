import logging

from typing import List
from datetime import timedelta

from common.utils.env_var import EnvVar
from common.utils.env_vars import EnvVars

class DeyeStorageConfig:
  def __init__(self):
    self._server_port = EnvVar("SERVER_PORT", "80", "Local port to listen on")
    self._max_keys_count = EnvVar("MAX_KEYS_COUNT", "32", "Maximum number of top-level keys in storage")
    self._max_json_size = EnvVar("MAX_JSON_SIZE", str(32 * 1024), "Maximum JSON size in bytes for incoming POST body")
    self._max_json_storage_size = EnvVar("MAX_JSON_STORAGE_SIZE", str(256 * 1024),
                                         "Maximum total JSON storage size per key in bytes")
    self._stop_signal = EnvVar("STOP_SIGNAL", "", "Signal name for grace shutdown")
    self._shutdown_delay = EnvVar("SHUTDOWN_DELAY_SEC", "15", "Grace shutdown delay, seconds")
    self._storage_save_interval = EnvVar("STORAGE_SAVE_INTERVAL_MIN", "5", "Auto save interval, minutes")

    self._server_host = '0.0.0.0'

    self._all_vars: List[EnvVar] = [
      EnvVars.DEYE_LOG_NAME,
      self._server_port,
      self._max_keys_count,
      self._max_json_size,
      self._max_json_storage_size,
      self._stop_signal,
      self._shutdown_delay,
      self._storage_save_interval,
    ]

  @property
  def LOG_NAME(self) -> str:
    return EnvVars.DEYE_LOG_NAME.value

  @property
  def SERVER_HOST(self) -> str:
    return self._server_host

  @property
  def SERVER_PORT(self) -> int:
    return self._server_port.as_int()

  @property
  def MAX_KEYS_COUNT(self) -> int:
    return self._max_keys_count.as_int()

  @property
  def MAX_JSON_SIZE(self) -> int:
    return self._max_json_size.as_int()

  @property
  def MAX_JSON_STORAGE_SIZE(self) -> int:
    return self._max_json_storage_size.as_int()

  @property
  def STOP_SIGNAL(self) -> str:
    return self._stop_signal.as_not_empty_value()

  @property
  def SHUTDOWN_DELAY(self) -> timedelta:
    value = self._shutdown_delay.as_int()
    if not (0 <= value <= 60):
      raise ValueError(f"{self._shutdown_delay.name} should be from 0 to 60 seconds")
    return timedelta(seconds = value)

  @property
  def STORAGE_SAVE_INTERVAL(self) -> timedelta:
    value = self._storage_save_interval.as_int()
    if not (1 <= value <= 60):
      raise ValueError(f"{self._storage_save_interval.name} should be from 1 to 60 minutes")
    return timedelta(minutes = value)

  def _get_max_var_length(self) -> int:
    return max((len(var.name) for var in self._all_vars), default = 0)

  def print_usage(self, logger: logging.Logger):
    logger.info("Available environment variables:")
    len = self._get_max_var_length()
    for var in self._all_vars:
      default_str = f" (default: {var.default})" if var.default else ""
      logger.info(f"  {var.name:<{len}} - {var.description}{default_str}")

  def print_config(self, logger: logging.Logger):
    len = self._get_max_var_length()
    for var in self._all_vars:
      logger.info(f"{var.name:<{len}} : {var.value}")

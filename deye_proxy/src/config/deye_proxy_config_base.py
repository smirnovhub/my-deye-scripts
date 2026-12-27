import sys
import logging

from typing import List

from common.utils.env_var import EnvVar
from common.utils.env_vars import EnvVars

class DeyeBaseProxyConfig:
  def __init__(self):
    self._logger_host = EnvVar("LOGGER_HOST", "", "IP/Hostname of the inverter logger (mandatory)")
    self._logger_port = EnvVar("LOGGER_PORT", "8899", "Target port on the logger")
    self._proxy_port = EnvVar("PROXY_PORT", "8899", "Local port to listen on")
    self._log_level = EnvVar("LOG_LEVEL", "INFO", "Log level for logging")

    self._proxy_host = "0.0.0.0"

    self._all_vars: List[EnvVar] = [
      EnvVars.DEYE_LOG_NAME,
      self._logger_host,
      self._logger_port,
      self._proxy_port,
      self._log_level,
    ]

    self._logger = logging.getLogger()

  @property
  def LOG_NAME(self) -> str:
    return EnvVars.DEYE_LOG_NAME.value

  @property
  def LOGGER_HOST(self) -> str:
    return self._logger_host.value

  @property
  def LOGGER_PORT(self) -> int:
    return self._logger_port.as_int()

  @property
  def PROXY_HOST(self) -> str:
    return self._proxy_host

  @property
  def PROXY_PORT(self) -> int:
    return self._proxy_port.as_int()

  @property
  def LOG_LEVEL(self) -> str:
    return self._log_level.value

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
      val = "********" if "pass" in var.name.lower() else var.value
      logger.info(f"{var.name:<{len}} : {val}")

  def validate_or_exit(self, logger: logging.Logger):
    for var in self._all_vars:
      if not var.value:
        self.print_usage(logger)
        logger.error(f"  {var.name} can't be empty")
        sys.exit(1)

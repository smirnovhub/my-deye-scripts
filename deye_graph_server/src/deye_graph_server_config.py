import logging

from typing import List

from common.utils.env_var import EnvVar
from common.utils.env_vars import EnvVars

class DeyeGraphServerConfig:
  def __init__(self) -> None:
    self._server_host = "0.0.0.0"

    self._all_vars: List[EnvVar] = [
      EnvVars.DEYE_LOG_NAME,
      EnvVars.HTTP_SERVER_PORT,
      EnvVars.DEYE_DATA_COLLECTOR_DIR,
    ]

  @property
  def LOG_NAME(self) -> str:
    return EnvVars.DEYE_LOG_NAME.value

  @property
  def DEYE_DATA_COLLECTOR_DIR(self) -> str:
    return EnvVars.DEYE_DATA_COLLECTOR_DIR.value

  @property
  def SERVER_HOST(self) -> str:
    return self._server_host

  @property
  def SERVER_PORT(self) -> int:
    return EnvVars.HTTP_SERVER_PORT.as_int()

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
      logger.info(f"{var.name:<{len}} : {var.value}")

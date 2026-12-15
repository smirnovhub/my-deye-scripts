import sys
import logging

from typing import List
from common.utils.env_var import EnvVar
from common.utils.env_vars import EnvVars

class DeyeProxyConfig:
  def __init__(self):
    self.__logger_host = EnvVar("LOGGER_HOST", "", "IP/Hostname of the inverter logger (mandatory)")
    self.__logger_port = EnvVar("LOGGER_PORT", "8899", "Target port on the logger")
    self.__proxy_port = EnvVar("PROXY_PORT", "8899", "Local port to listen on")
    self.__max_connections = EnvVar("MAX_CONCURRENT_CONNECTIONS", "10", "Max simultaneous connections")

    # Maximum time (in seconds) a client is allowed to wait for acquiring the
    # global lock before starting a session.
    # If the lock is not acquired within this period, the client connection is
    # terminated to prevent excessive queue buildup and resource exhaustion.
    # This timeout should be slightly higher than SESSION_TIMEOUT to account for
    # the maximum possible duration of an active session plus cleanup overhead.
    self.__client_wait_timeout = EnvVar("CLIENT_WAIT_TIMEOUT", "15", "Timeout for client queue wait")

    # Maximum time (in seconds) allowed to establish the TCP connection to the logger.
    # If the connection attempt does not complete within this time, a socket.timeout
    # exception is raised and the session is aborted.
    self.__connect_timeout = EnvVar("CONNECT_TIMEOUT", "5", "Timeout for logger connection")

    # Maximum inactivity time (in seconds) while waiting for data from the client.
    # If the client does not send any data within this period, the proxy assumes
    # the client connection is idle or stalled and terminates the session.
    self.__client_idle_timeout = EnvVar("CLIENT_IDLE_TIMEOUT", "3", "Inactivity timeout for client")

    # Maximum inactivity time (in seconds) while waiting for data from the logger device.
    # If no data is received from the logger within this period, the proxy assumes
    # the logger connection is stalled or broken and terminates the session.
    self.__logger_idle_timeout = EnvVar("LOGGER_IDLE_TIMEOUT", "5", "Inactivity timeout for logger")

    # Maximum total lifetime of a session (in seconds), regardless of activity.
    # When this limit is reached, the proxy forcibly terminates the session to
    # ensure the logger resource is eventually released.
    self.__session_timeout = EnvVar("SESSION_TIMEOUT", "10", "Maximum duration for session")

    self.__read_only = EnvVar("READ_ONLY", "FALSE", "Is proxy in read-only mode (TRUE/FALSE)")
    self.__logger_serial = EnvVar("LOGGER_SERIAL", "0",
                                  "Real logger serial number to call from real inverter in read-only mode (optional)")
    self.__logger_fake_serial = EnvVar(
      "LOGGER_FAKE_SERIAL", "0", "Fake logger serial number to use with untrusted clients in read-only mode (optional)")

    self.__cache_update_interval = EnvVar("CACHE_UPDATE_INTERVAL", "15", "Interval for cache updates, sec")

    self.__cache_purge_timeout = EnvVar("CACHE_PURGE_TIMEOUT", "300", "Timeout for cache purging, sec")

    self.__log_level = EnvVar("LOG_LEVEL", "INFO", "Log level for logging")

    self.__proxy_host = '0.0.0.0'

    self.__all_vars: List[EnvVar] = [
      EnvVars.DEYE_LOG_NAME,
      self.__logger_host,
      self.__logger_port,
      self.__proxy_port,
      self.__max_connections,
      self.__client_wait_timeout,
      self.__connect_timeout,
      self.__client_idle_timeout,
      self.__logger_idle_timeout,
      self.__session_timeout,
      self.__read_only,
      self.__logger_serial,
      self.__logger_fake_serial,
      self.__cache_update_interval,
      self.__cache_purge_timeout,
      self.__log_level,
    ]

    self.__logger = logging.getLogger()

  @property
  def LOG_NAME(self) -> str:
    return EnvVars.DEYE_LOG_NAME.value

  @property
  def LOGGER_HOST(self) -> str:
    return self.__logger_host.value

  @property
  def LOGGER_PORT(self) -> int:
    return self.__logger_port.as_int()

  @property
  def LOGGER_SERIAL(self) -> int:
    return self.__logger_serial.as_int()

  @property
  def LOGGER_FAKE_SERIAL(self) -> int:
    return self.__logger_fake_serial.as_int()

  @property
  def PROXY_HOST(self) -> str:
    return self.__proxy_host

  @property
  def PROXY_PORT(self) -> int:
    return self.__proxy_port.as_int()

  @property
  def MAX_CONCURRENT_CONNECTIONS(self) -> int:
    return self.__max_connections.as_int()

  @property
  def CLIENT_WAIT_TIMEOUT(self) -> int:
    return self.__client_wait_timeout.as_int()

  @property
  def CONNECT_TIMEOUT(self) -> float:
    return self.__connect_timeout.as_float()

  @property
  def CLIENT_IDLE_TIMEOUT(self) -> float:
    return self.__client_idle_timeout.as_float()

  @property
  def LOGGER_IDLE_TIMEOUT(self) -> float:
    return self.__logger_idle_timeout.as_float()

  @property
  def SESSION_TIMEOUT(self) -> float:
    return self.__session_timeout.as_float()

  @property
  def READ_ONLY(self) -> bool:
    return self.__read_only.value.lower() == "true"

  @property
  def CACHE_UPDATE_INTERVAL(self) -> int:
    return self.__cache_update_interval.as_int()

  @property
  def CACHE_PURGE_TIMEOUT(self) -> int:
    return self.__cache_purge_timeout.as_int()

  @property
  def LOG_LEVEL(self) -> str:
    return self.__log_level.value

  def _get_max_var_length(self) -> int:
    return max((len(var.name) for var in self.__all_vars), default = 0)

  def validate_or_exit(self):
    """Validate that mandatory settings are present, otherwise exit."""
    if not self.LOGGER_HOST:
      len = self._get_max_var_length()
      self.__logger.error(f"Environment variable '{self.__logger_host.name}' is not set. Exiting.")
      self.__logger.error("Available environment variables:")
      for var in self.__all_vars:
        default_str = f" (default: {var.default})" if var.default else ""
        self.__logger.error(f"  {var.name:<{len}} - {var.description}{default_str}")
      sys.exit(1)

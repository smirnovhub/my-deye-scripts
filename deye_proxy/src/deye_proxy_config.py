import sys
import logging

from typing import List

from common.utils.env_var import EnvVar
from common.utils.env_vars import EnvVars

class DeyeProxyConfig:
  def __init__(self):
    self._logger_host = EnvVar("LOGGER_HOST", "", "IP/Hostname of the inverter logger (mandatory)")
    self._logger_port = EnvVar("LOGGER_PORT", "8899", "Target port on the logger")
    self._proxy_port = EnvVar("PROXY_PORT", "8899", "Local port to listen on")
    self._max_connections = EnvVar("MAX_CONCURRENT_CONNECTIONS", "10", "Max simultaneous connections")

    # Maximum time (in seconds) a client is allowed to wait for acquiring the
    # global lock before starting a session.
    # If the lock is not acquired within this period, the client connection is
    # terminated to prevent excessive queue buildup and resource exhaustion.
    # This timeout should be slightly higher than SESSION_TIMEOUT to account for
    # the maximum possible duration of an active session plus cleanup overhead.
    self._client_wait_timeout = EnvVar("CLIENT_WAIT_TIMEOUT", "15", "Timeout for client queue wait")

    # Maximum time (in seconds) allowed to establish the TCP connection to the logger.
    # If the connection attempt does not complete within this time, a socket.timeout
    # exception is raised and the session is aborted.
    self._connect_timeout = EnvVar("CONNECT_TIMEOUT", "5", "Timeout for logger connection")

    # Maximum inactivity time (in seconds) while waiting for data from the client.
    # If the client does not send any data within this period, the proxy assumes
    # the client connection is idle or stalled and terminates the session.
    self._client_idle_timeout = EnvVar("CLIENT_IDLE_TIMEOUT", "3", "Inactivity timeout for client")

    # Maximum inactivity time (in seconds) while waiting for data from the logger device.
    # If no data is received from the logger within this period, the proxy assumes
    # the logger connection is stalled or broken and terminates the session.
    self._logger_idle_timeout = EnvVar("LOGGER_IDLE_TIMEOUT", "5", "Inactivity timeout for logger")

    # Maximum total lifetime of a session (in seconds), regardless of activity.
    # When this limit is reached, the proxy forcibly terminates the session to
    # ensure the logger resource is eventually released.
    self._session_timeout = EnvVar("SESSION_TIMEOUT", "10", "Maximum duration for session")

    self._read_only = EnvVar("READ_ONLY", "FALSE", "Is proxy in read-only mode (TRUE/FALSE)")
    self._logger_serial = EnvVar("LOGGER_SERIAL", "0",
                                 "Real logger serial number to call from real inverter in read-only mode (optional)")
    self._logger_fake_serial = EnvVar(
      "LOGGER_FAKE_SERIAL", "0", "Fake logger serial number to use with untrusted clients in read-only mode (optional)")

    self._cache_update_interval = EnvVar("CACHE_UPDATE_INTERVAL", "15", "Interval for cache updates, sec")

    self._cache_purge_timeout = EnvVar("CACHE_PURGE_TIMEOUT", "300", "Timeout for cache purging, sec")

    self._log_level = EnvVar("LOG_LEVEL", "INFO", "Log level for logging")

    self._proxy_host = '0.0.0.0'

    self._all_vars: List[EnvVar] = [
      EnvVars.DEYE_LOG_NAME,
      self._logger_host,
      self._logger_port,
      self._proxy_port,
      self._max_connections,
      self._client_wait_timeout,
      self._connect_timeout,
      self._client_idle_timeout,
      self._logger_idle_timeout,
      self._session_timeout,
      self._read_only,
      self._logger_serial,
      self._logger_fake_serial,
      self._cache_update_interval,
      self._cache_purge_timeout,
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
  def LOGGER_SERIAL(self) -> int:
    return self._logger_serial.as_int()

  @property
  def LOGGER_FAKE_SERIAL(self) -> int:
    return self._logger_fake_serial.as_int()

  @property
  def PROXY_HOST(self) -> str:
    return self._proxy_host

  @property
  def PROXY_PORT(self) -> int:
    return self._proxy_port.as_int()

  @property
  def MAX_CONCURRENT_CONNECTIONS(self) -> int:
    return self._max_connections.as_int()

  @property
  def CLIENT_WAIT_TIMEOUT(self) -> int:
    return self._client_wait_timeout.as_int()

  @property
  def CONNECT_TIMEOUT(self) -> float:
    return self._connect_timeout.as_float()

  @property
  def CLIENT_IDLE_TIMEOUT(self) -> float:
    return self._client_idle_timeout.as_float()

  @property
  def LOGGER_IDLE_TIMEOUT(self) -> float:
    return self._logger_idle_timeout.as_float()

  @property
  def SESSION_TIMEOUT(self) -> float:
    return self._session_timeout.as_float()

  @property
  def READ_ONLY(self) -> bool:
    return self._read_only.value.lower() == "true"

  @property
  def CACHE_UPDATE_INTERVAL(self) -> int:
    return self._cache_update_interval.as_int()

  @property
  def CACHE_PURGE_TIMEOUT(self) -> int:
    return self._cache_purge_timeout.as_int()

  @property
  def LOG_LEVEL(self) -> str:
    return self._log_level.value

  def _get_max_var_length(self) -> int:
    return max((len(var.name) for var in self._all_vars), default = 0)

  def validate_or_exit(self):
    """Validate that mandatory settings are present, otherwise exit."""
    if not self.LOGGER_HOST:
      len = self._get_max_var_length()
      self._logger.error(f"Environment variable '{self._logger_host.name}' is not set. Exiting.")
      self._logger.error("Available environment variables:")
      for var in self._all_vars:
        default_str = f" (default: {var.default})" if var.default else ""
        self._logger.error(f"  {var.name:<{len}} - {var.description}{default_str}")
      sys.exit(1)

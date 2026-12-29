from common.utils.env_var import EnvVar

from deye_proxy.src.config.deye_proxy_config_base import DeyeBaseProxyConfig

class DeyeReadWriteProxyConfig(DeyeBaseProxyConfig):
  def __init__(self) -> None:
    super().__init__()

    self._max_connections = EnvVar("MAX_CONCURRENT_CONNECTIONS", "10", "Max simultaneous connections")

    # Maximum time (in seconds) a client is allowed to wait for acquiring the
    # global lock before starting a session.
    # If the lock is not acquired within this period, the client connection is
    # terminated to prevent excessive queue buildup and resource exhaustion.
    # This timeout should be slightly higher than SESSION_TIMEOUT to account for
    # the maximum possible duration of an active session plus cleanup overhead.
    self._client_wait_timeout = EnvVar("CLIENT_WAIT_TIMEOUT", "15", "Timeout for client queue wait, sec")

    # Maximum time (in seconds) allowed to establish the TCP connection to the logger.
    # If the connection attempt does not complete within this time, a socket.timeout
    # exception is raised and the session is aborted.
    self._connect_timeout = EnvVar("CONNECT_TIMEOUT", "5", "Timeout for logger connection, sec")

    # Maximum inactivity time (in seconds) while waiting for data from the client.
    # If the client does not send any data within this period, the proxy assumes
    # the client connection is idle or stalled and terminates the session.
    self._client_idle_timeout = EnvVar("CLIENT_IDLE_TIMEOUT", "3", "Inactivity timeout for client, sec")

    # Maximum inactivity time (in seconds) while waiting for data from the logger device.
    # If no data is received from the logger within this period, the proxy assumes
    # the logger connection is stalled or broken and terminates the session.
    self._logger_idle_timeout = EnvVar("LOGGER_IDLE_TIMEOUT", "5", "Inactivity timeout for logger, sec")

    # Maximum total lifetime of a session (in seconds), regardless of activity.
    # When this limit is reached, the proxy forcibly terminates the session to
    # ensure the logger resource is eventually released.
    self._session_timeout = EnvVar("SESSION_TIMEOUT", "10", "Maximum duration for session, sec")

    self._all_vars.extend([
      self._max_connections,
      self._client_wait_timeout,
      self._connect_timeout,
      self._client_idle_timeout,
      self._logger_idle_timeout,
      self._session_timeout,
    ])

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

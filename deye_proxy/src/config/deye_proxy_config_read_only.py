from datetime import timedelta

from common.utils.env_var import EnvVar
from deye_proxy.src.config.deye_proxy_config_base import DeyeBaseProxyConfig

class DeyeReadOnlyProxyConfig(DeyeBaseProxyConfig):
  def __init__(self) -> None:
    super().__init__()

    self._logger_serial = EnvVar("LOGGER_SERIAL", "",
                                 "Real logger serial number to call from real inverter in read-only mode (optional)")
    self._logger_fake_serial = EnvVar(
      "LOGGER_FAKE_SERIAL", "", "Fake logger serial number to use with untrusted clients in read-only mode (optional)")

    self._cache_update_interval = EnvVar("CACHE_UPDATE_INTERVAL", "15", "Interval for cache updates, sec")

    self._cache_purge_timeout = EnvVar("CACHE_PURGE_TIMEOUT", "300", "Timeout for cache purging, sec")

    self._all_vars.extend([
      self._logger_serial,
      self._logger_fake_serial,
      self._cache_update_interval,
      self._cache_purge_timeout,
    ])

  @property
  def LOGGER_SERIAL(self) -> int:
    return self._logger_serial.as_int()

  @property
  def LOGGER_FAKE_SERIAL(self) -> int:
    return self._logger_fake_serial.as_int()

  @property
  def CACHE_UPDATE_INTERVAL(self) -> timedelta:
    value = self._cache_update_interval.as_int()
    return timedelta(seconds = value)

  @property
  def CACHE_PURGE_TIMEOUT(self) -> timedelta:
    value = self._cache_purge_timeout.as_int()
    return timedelta(seconds = value)

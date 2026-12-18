import asyncio
import logging

from datetime import date
from http import HTTPStatus
from urllib.parse import urljoin

from common.blackout.kyivstar_ups_soc_state import KyivstarUpsSocState
from common.blackout.outage.outage_grid_state import OutageGridState
from common.current_limit.current_limit_config_dto import CurrentLimitConfigDto
from common.current_limit.current_limit_data_holder import CurrentLimitDataHolder
from common.current_limit.current_limit_settings_dto import CurrentLimitSettingsDto
from common.utils.env_utils import EnvUtils
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync

class CurrentLimitHelper:
  CURRENT_LIMIT_CONFIG_URL = "/storage/current-limit-config"
  CURRENT_LIMIT_SETTINGS_URL = "/storage/current-limit-settings"
  KYIVSTAR_UPS_SOC_STATE_URL = "/storage/kyivstar-ups-soc"
  OUTAGE_GRID_STATE_URL = "/storage/outage-grid-state"

  @staticmethod
  async def load_all() -> CurrentLimitDataHolder:
    config, settings, ups_state, grid_state = await asyncio.gather(
      CurrentLimitHelper.load_config(),
      CurrentLimitHelper.load_settings(),
      CurrentLimitHelper.load_kyivstar_ups_soc_state(),
      CurrentLimitHelper.load_outage_grid_state(),
    )

    return CurrentLimitDataHolder(
      config = config,
      settings = settings,
      ups_soc_state = ups_state,
      grid_state = grid_state,
    )

  @staticmethod
  async def load_config() -> CurrentLimitConfigDto:
    server_url = EnvUtils.get_remote_cache_server_url()
    url = urljoin(server_url, CurrentLimitHelper.CURRENT_LIMIT_CONFIG_URL)
    session = await HttpSessionSingletonAsync.get_session()

    async with session.get(url) as response:
      # Read response body first to ensure it is always consumed
      payload = await response.text()

      if response.status == HTTPStatus.NOT_FOUND:
        logging.warning(f"Current limit config not found at {url}, returning default config")
        return CurrentLimitConfigDto()

      response.raise_for_status()
      config = CurrentLimitConfigDto.from_json(payload)

      today = date.today()
      config.dont_regulate_dates = [d for d in config.dont_regulate_dates if d >= today]

      return config

  @staticmethod
  async def save_config(config: CurrentLimitConfigDto) -> None:
    today = date.today()
    config.dont_regulate_dates = [d for d in config.dont_regulate_dates if d >= today]

    server_url = EnvUtils.get_remote_cache_server_url()
    url = urljoin(server_url, CurrentLimitHelper.CURRENT_LIMIT_CONFIG_URL)
    session = await HttpSessionSingletonAsync.get_session()

    async with session.post(url, json = config.to_dict()) as response:
      # Read the entire response body to allow aiohttp to reuse the connection (Keep-Alive)
      await response.read()
      response.raise_for_status()

  @staticmethod
  async def load_settings() -> CurrentLimitSettingsDto:
    server_url = EnvUtils.get_remote_cache_server_url()
    url = urljoin(server_url, CurrentLimitHelper.CURRENT_LIMIT_SETTINGS_URL)
    session = await HttpSessionSingletonAsync.get_session()

    async with session.get(url) as response:
      # Read response body first to ensure it is always consumed
      payload = await response.text()

      if response.status == HTTPStatus.NOT_FOUND:
        logging.warning(f"Current limit settings not found at {url}, returning default settings")
        return CurrentLimitSettingsDto()

      response.raise_for_status()
      return CurrentLimitSettingsDto.from_json(payload)

  @staticmethod
  async def save_settings(settings: CurrentLimitSettingsDto) -> None:
    server_url = EnvUtils.get_remote_cache_server_url()
    url = urljoin(server_url, CurrentLimitHelper.CURRENT_LIMIT_SETTINGS_URL)
    session = await HttpSessionSingletonAsync.get_session()

    async with session.post(url, json = settings.to_dict()) as response:
      # Read the entire response body to allow aiohttp to reuse the connection (Keep-Alive)
      await response.read()
      response.raise_for_status()

  @staticmethod
  async def load_kyivstar_ups_soc_state() -> KyivstarUpsSocState:
    server_url = EnvUtils.get_remote_cache_server_url()
    url = urljoin(server_url, CurrentLimitHelper.KYIVSTAR_UPS_SOC_STATE_URL)
    session = await HttpSessionSingletonAsync.get_session()

    async with session.get(url) as response:
      # Read response body first to ensure it is always consumed
      payload = await response.text()

      if response.status == HTTPStatus.NOT_FOUND:
        logging.warning(f"Kyivstar UPS SoC state not found at {url}, returning default state")
        return KyivstarUpsSocState()

      response.raise_for_status()

      return KyivstarUpsSocState.from_json(payload)

  @staticmethod
  async def save_kyivstar_ups_soc_state(state: KyivstarUpsSocState) -> None:
    server_url = EnvUtils.get_remote_cache_server_url()
    url = urljoin(server_url, CurrentLimitHelper.KYIVSTAR_UPS_SOC_STATE_URL)
    session = await HttpSessionSingletonAsync.get_session()

    async with session.post(url, json = state.to_dict()) as response:
      # Read the entire response body to allow aiohttp to reuse the connection (Keep-Alive)
      await response.read()

      if response.status != HTTPStatus.OK:
        logging.error(f"Failed to save Kyivstar UPS SOC to {url}, status code: {response.status}")

      response.raise_for_status()

  @staticmethod
  async def load_outage_grid_state() -> OutageGridState:
    server_url = EnvUtils.get_remote_cache_server_url()
    url = urljoin(server_url, CurrentLimitHelper.OUTAGE_GRID_STATE_URL)
    session = await HttpSessionSingletonAsync.get_session()

    async with session.get(url) as response:
      # Read response body first to ensure it is always consumed
      payload = await response.text()

      if response.status == HTTPStatus.NOT_FOUND:
        logging.warning(f"Outage grid state not found at {url}, returning default state")
        return OutageGridState()

      response.raise_for_status()

      return OutageGridState.from_json(payload)

  @staticmethod
  async def save_outage_grid_state(state: OutageGridState) -> None:
    server_url = EnvUtils.get_remote_cache_server_url()
    url = urljoin(server_url, CurrentLimitHelper.OUTAGE_GRID_STATE_URL)
    session = await HttpSessionSingletonAsync.get_session()

    async with session.post(url, json = state.to_dict()) as response:
      # Read the entire response body to allow aiohttp to reuse the connection (Keep-Alive)
      await response.read()

      if response.status != HTTPStatus.OK:
        logging.error(f"Failed to save outage grid state to {url}, status code: {response.status}")

      response.raise_for_status()

  @staticmethod
  async def check_storage_server_available() -> None:
    server_url = EnvUtils.get_remote_cache_server_url()
    url = urljoin(server_url, "/ping")
    session = await HttpSessionSingletonAsync.get_session()

    async with session.get(url) as response:
      # Read the entire response body to allow aiohttp to reuse the connection (Keep-Alive)
      await response.read()
      response.raise_for_status()

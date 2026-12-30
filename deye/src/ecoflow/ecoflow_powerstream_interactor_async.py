import aiohttp
import logging

from http import HTTPStatus
from datetime import timedelta
from typing import Any, Dict, List, Optional

from common.exceptions.ecoflow_exceptions import EcoflowHttpErrorException
from common.exceptions.ecoflow_exceptions import EcoflowResponseErrorException
from common.utils.async_rate_limiter import AsyncRateLimiter
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync
from deye.src.ecoflow.ecoflow_device import EcoflowDevice
from deye.src.ecoflow.ecoflow_device_status import EcoflowDeviceStatus
from deye.src.ecoflow.ecoflow_devices import EcoflowDevices
from deye.src.ecoflow.ecoflow_utils import EcoflowUtils

class EcoflowPowerStreamInteractorAsync:
  """
  Interacts with Ecoflow devices over the Ecoflow cloud API.

  Provides methods to:
  - Retrieve online device list
  - Get device power usage
  - Set device power limits
  - Handle API errors

  Parameters:
    access_key (str): Ecoflow API access key.
    secret_key (str): Ecoflow API secret key.
    **kwargs: Any: Optional keyword arguments:
      - name (str): Name identifier for logging (default: 'ecoflow').
      - verbose (bool): Enable verbose logging (default: False).
  """
  def __init__(
    self,
    access_key: str,
    secret_key: str,
    delay_between_requests: Optional[timedelta] = None,
    **kwargs: Any,
  ) -> None:
    self._access_key = access_key
    self._secret_key = secret_key
    self._name = kwargs.get("name", "ecoflow")
    self._verbose = kwargs.get("verbose", False)
    self._quota_url = "https://api.ecoflow.com/iot-open/sign/device/quota"
    self._device_url = "https://api.ecoflow.com/iot-open/sign/device/list"
    self._set_permanent_watts_cmd = "WN511_SET_PERMANENT_WATTS_PACK"
    self._permanent_watts_field = "20_1.permanentWatts"
    self._pv1_input_watts_field = "20_1.pv1InputWatts"
    self._pv2_input_watts_field = "20_1.pv2InputWatts"
    self._inverter_output_watts_field = "20_1.invOutputWatts"
    self._power_scale = 10
    delay = delay_between_requests if delay_between_requests else timedelta()
    self._rate_limiter = AsyncRateLimiter(delay = delay, verbose = self._verbose)
    self._logger = logging.getLogger()

  def _get_device_status(self, device: EcoflowDevice, payload: Dict[str, Any]) -> EcoflowDeviceStatus:
    """
    Get the online status of a specific device from API payload.

    Parameters:
      device (EcoflowDevice): Device instance to check.
      payload (Dict[str, Any]): JSON payload from the device list API.

    Returns:
      EcoflowDeviceStatus: Status of the device (online, offline, unknown, etc.).
    """
    for status in payload.get("data", []):
      if status.get("sn") == device.serial and status.get("productName") == device.device_type:
        online_status = status.get("online", 0)
        for state in EcoflowDeviceStatus:
          if online_status == state.value:
            return state
        return EcoflowDeviceStatus.unknown

    return EcoflowDeviceStatus.unknown

  async def get_online_devices(self, devices: EcoflowDevices) -> List[EcoflowDevice]:
    """
    Return a list of devices that are currently online.

    Parameters:
      devices (EcoflowDevices): Collection of devices to check.

    Raises:
      EcoflowException: If API call fails or returns an error.

    Returns:
      List[EcoflowDevice]: Devices that are online according to the API.
    """
    if self._verbose:
      self._logger.info(f"{self._name}: getting devices list...")

    async with await self._get_request(
        self._device_url,
        self._access_key,
        self._secret_key,
    ) as response:
      if response.status != HTTPStatus.OK:
        if self._verbose:
          self._logger.info(f"{self._name}: server returned http error {response.status} while getting devices list")
        raise EcoflowHttpErrorException(
          f"{self._name}: server returned http error {response.status} while getting devices list")

      js = await response.json()

    self._check_error(js, "getting devices list")

    if self._verbose:
      self._logger.info(f"{self._name}: get_online_devices() result {js}")

    online_devices = []

    for device in devices.devices:
      device_status = self._get_device_status(device, js)
      if device_status == EcoflowDeviceStatus.online:
        online_devices.append(device)

      if self._verbose:
        self._logger.info(f"{self._name}: device {device.name} status is {device_status.name}")

    return online_devices

  async def get_all_quotas(self, device: EcoflowDevice) -> Dict[str, Any]:
    """
    Retrieve all available quota values for a device via GET /quota/all.

    Parameters:
      device (EcoflowDevice): Device to query.

    Raises:
      EcoflowHttpErrorException: If HTTP request fails.
      EcoflowResponseErrorException: If API returns an error or invalid payload.

    Returns:
      Dict[str, Any]: Dictionary of all quota keys and values from the response.
    """
    all_quota_url = f"{self._quota_url}/all"
    query_params = {"sn": device.serial}

    if self._verbose:
      self._logger.info(f"{self._name}: getting all quotas for {device.name}...")

    async with await self._get_request(
        all_quota_url,
        self._access_key,
        self._secret_key,
        query_params,
    ) as response:
      if response.status != HTTPStatus.OK:
        if self._verbose:
          self._logger.info(
            f"{self._name}: server returned http error {response.status} while getting all quotas for {device.name}")
        raise EcoflowHttpErrorException(
          f"{self._name}: server returned http error {response.status} while getting all quotas for {device.name}")

      js = await response.json()

    self._check_error(js, device.name)

    if self._verbose:
      self._logger.info(f"{self._name}: get_all_quotas() result {js}")

    quota_data = js.get("data")

    if not isinstance(quota_data, dict):
      raise EcoflowResponseErrorException(
        f"{self._name}: invalid 'data' field in all-quotas response for {device.name}")

    return quota_data

  async def get_solar_power(self, device: EcoflowDevice) -> int:
    """
    Retrieve current solar PV generation power in watts for a device.

    Parameters:
      device (EcoflowDevice): Device to query.

    Raises:
      EcoflowHttpErrorException: If HTTP request fails.
      EcoflowResponseErrorException: If API returns an error or invalid payload.

    Returns:
      int: Total solar input power in watts across PV channels.
    """
    if self._verbose:
      self._logger.info(f"{self._name}: getting solar power for {device.name}...")

    payload = {
      "sn": device.serial,
      "params": {
        "quotas": [
          self._pv1_input_watts_field,
          self._pv2_input_watts_field,
        ]
      },
    }

    async with await self._post_request(
        self._quota_url,
        self._access_key,
        self._secret_key,
        payload,
    ) as response:
      if response.status != HTTPStatus.OK:
        if self._verbose:
          self._logger.info(
            f"{self._name}: server returned http error {response.status} while getting solar power for {device.name}")
        raise EcoflowHttpErrorException(
          f"{self._name}: server returned http error {response.status} while getting solar power for {device.name}")

      js = await response.json()

    self._check_error(js, device.name)

    if self._verbose:
      self._logger.info(f"{self._name}: get_solar_power() result {js}")

    quota_data = js.get("data") or {}
    pv1_watts = float(quota_data.get(self._pv1_input_watts_field) or 0) / self._power_scale
    pv2_watts = float(quota_data.get(self._pv2_input_watts_field) or 0) / self._power_scale
    total_power = round(pv1_watts + pv2_watts)

    if self._verbose:
      self._logger.info(
        f"{self._name}: solar power for {device.name} is {total_power} W (pv1={pv1_watts} W, pv2={pv2_watts} W)")

    return total_power

  async def get_inverter_output_power(self, device: EcoflowDevice) -> int:
    """
    Retrieve current inverter output power in watts for a device.

    Parameters:
      device (EcoflowDevice): Device to query.

    Raises:
      EcoflowHttpErrorException: If HTTP request fails.
      EcoflowResponseErrorException: If API returns an error or invalid payload.

    Returns:
      int: Current inverter output power in watts.
    """
    if self._verbose:
      self._logger.info(f"{self._name}: getting inverter output power for {device.name}...")

    payload = {
      "sn": device.serial,
      "params": {
        "quotas": [
          self._inverter_output_watts_field,
        ]
      },
    }

    async with await self._post_request(
        self._quota_url,
        self._access_key,
        self._secret_key,
        payload,
    ) as response:
      if response.status != HTTPStatus.OK:
        if self._verbose:
          self._logger.info(
            f"{self._name}: server returned http error {response.status} while getting inverter output power for {device.name}"
          )
        raise EcoflowHttpErrorException(
          f"{self._name}: server returned http error {response.status} while getting inverter output power for {device.name}"
        )

      js = await response.json()

    self._check_error(js, device.name)

    if self._verbose:
      self._logger.info(f"{self._name}: get_inverter_output_power() result {js}")

    quota_data = js.get("data") or {}
    output_watts = float(quota_data.get(self._inverter_output_watts_field) or 0) / self._power_scale
    result = round(output_watts)

    if self._verbose:
      self._logger.info(f"{self._name}: inverter output power for {device.name} is {result} W")

    return result

  async def get_power(self, device: EcoflowDevice) -> int:
    """
    Retrieve the current permanent power setting of a device.

    Parameters:
      device (EcoflowDevice): Device to query.

    Raises:
      EcoflowException: If API call fails or returns an error.

    Returns:
      int: Current power in watts (rounded from API value).
    """
    quotas = [self._permanent_watts_field]
    params = {"quotas": quotas}

    if self._verbose:
      self._logger.info(f"{self._name}: getting power for {device.name}...")

    payload = {
      "sn": device.serial,
      "params": params,
    }

    async with await self._post_request(
        self._quota_url,
        self._access_key,
        self._secret_key,
        payload,
    ) as response:
      if response.status != HTTPStatus.OK:
        if self._verbose:
          self._logger.info(
            f"{self._name}: server returned http error {response.status} while getting power for {device.name}")
        raise EcoflowHttpErrorException(
          f"{self._name}: server returned http error {response.status} while getting power for {device.name}")

      js = await response.json()

    self._check_error(js, device.name)

    if self._verbose:
      self._logger.info(f"{self._name}: get_power() result {js}")

    power = round(js["data"][self._permanent_watts_field] / self._power_scale)

    if self._verbose:
      self._logger.info(f"{self._name}: current power for {device.name} is {power} W")

    return power

  async def set_power(self, device: EcoflowDevice, power: int) -> None:
    """
    Set a new permanent power limit for a device.

    Parameters:
      device (EcoflowDevice): Device to configure.
      power (int): Power value in watts to set (clamped to device limits).

    Raises:
      EcoflowException: If API call fails or returns an error.
    """
    power = max(0, min(power, device.max_power))

    if self._verbose:
      self._logger.info(f"{self._name}: set new power for {device.name} to {power} W")

    payload = {
      "sn": device.serial,
      "cmdCode": self._set_permanent_watts_cmd,
      "params": {
        "permanentWatts": power * self._power_scale,
      },
    }

    async with await self._put_request(
        self._quota_url,
        self._access_key,
        self._secret_key,
        payload,
    ) as response:
      if response.status != HTTPStatus.OK:
        if self._verbose:
          self._logger.info(
            f"{self._name}: server returned http error {response.status} while setting power for {device.name}")
        raise EcoflowHttpErrorException(
          f"{self._name}: server returned http error {response.status} while setting power for {device.name}")

      js = await response.json()

    self._check_error(js, device.name)

    if self._verbose:
      self._logger.info(f"{self._name}: set_power() result {js}")

  def _check_error(self, js: Dict[str, Any], device_name: str) -> None:
    """
    Validate API response for errors and raise exception if needed.

    Parameters:
      js (Dict[str, Any]): JSON response from Ecoflow API.
      device_name (str): Name of the device related to this response.

    Raises:
      EcoflowException: If API response contains error code or invalid format.
    """
    if "code" not in js:
      raise EcoflowResponseErrorException(f"{self._name}: response missing 'code' field for {device_name}")

    try:
      code = int(js["code"])
    except Exception:
      raise EcoflowResponseErrorException(f"{self._name}: invalid 'code' value ({js['code']}) for {device_name}")

    if code != 0:
      message = f': {js["message"]}' if "message" in js else ""
      raise EcoflowResponseErrorException(f"{self._name}: server returned error code {code} for {device_name}{message}")

  async def _put_request(
    self,
    url: str,
    key: str,
    secret: str,
    params: Optional[Dict[str, Any]] = None,
  ) -> aiohttp.ClientResponse:
    """
    Send an HTTP PUT request with signed headers and optional JSON body.

    Args:
        url (str): URL to send the request to.
        key (str): API access key.
        secret (str): API secret for signing.
        params (dict, optional): Optional JSON body to include. Defaults to None.

    Returns:
        aiohttp.ClientResponse: Response object returned by the requests library.
    """
    self._logger.info(f"{self._name}: SEND PUT REQUEST")
    session = await HttpSessionSingletonAsync.get_session()
    headers = EcoflowUtils.get_headers(key, secret, params)

    async with self._rate_limiter:
      return await session.put(url, json = params, headers = headers)

  async def _get_request(
    self,
    url: str,
    key: str,
    secret: str,
    params: Optional[Dict[str, Any]] = None,
  ) -> aiohttp.ClientResponse:
    """
    Send an HTTP GET request with signed headers and optional query parameters.

    Args:
        url (str): URL to send the request to.
        key (str): API access key.
        secret (str): API secret for signing.
        params (dict, optional): Optional query parameters to include. Defaults to None.

    Returns:
        aiohttp.ClientResponse: Response object returned by the aiohttp client session.
    """
    self._logger.info(f"{self._name}: SEND GET REQUEST")
    session = await HttpSessionSingletonAsync.get_session()
    headers = EcoflowUtils.get_headers(key, secret, params)

    async with self._rate_limiter:
      return await session.get(url, params = params, headers = headers)

  async def _post_request(
    self,
    url: str,
    key: str,
    secret: str,
    params: Optional[Dict[str, Any]] = None,
  ) -> aiohttp.ClientResponse:
    """
    Send an HTTP POST request with signed headers and optional JSON body.

    Args:
        url (str): URL to send the request to.
        key (str): API access key.
        secret (str): API secret for signing.
        params (dict, optional): Optional JSON body to include. Defaults to None.

    Returns:
        aiohttp.ClientResponse: Response object returned by the requests library.
    """
    self._logger.info(f"{self._name}: SEND POST REQUEST")
    session = await HttpSessionSingletonAsync.get_session()
    headers = EcoflowUtils.get_headers(key, secret, params)

    async with self._rate_limiter:
      return await session.post(url, json = params, headers = headers)

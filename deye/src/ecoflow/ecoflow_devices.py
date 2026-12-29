import json

from typing import List

from common.utils.env_utils import EnvUtils
from common.utils.simple_singleton import singleton
from deye.src.ecoflow.ecoflow_device import EcoflowDevice

@singleton
class EcoflowDevices:
  def __init__(self) -> None:
    devices: List[EcoflowDevice] = []

    # Iterate to find all configured devices
    for i in range(1, 16):
      device_json = EnvUtils.get_ecoflow_device_json(i)

      # Stop the loop if the current devices is empty or not set
      if not device_json:
        break

      # Parse string back to dictionary
      device_dict = json.loads(device_json)
      if not device_dict:
        break

      # Append the devices if validation passes
      devices.append(EcoflowDevice(**device_dict))

    self.__devices = devices

  @property
  def devices(self) -> List[EcoflowDevice]:
    return self.__devices.copy()

  @property
  def devices_count(self) -> int:
    return len(self.__devices)

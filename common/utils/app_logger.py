from typing import Union
from abc import ABC, abstractmethod

from common.utils.log_utils import LogUtils

ExcInfoType = Union[bool, BaseException, None]

class AppLogger(ABC):
  def __init__(self) -> None:
    self._logger = LogUtils.setup_hourly_overwrite_file_logger(
      log_dir = self.get_log_dir_name(),
      log_file_template = self.get_log_file_template(),
      log_to_console = self.log_to_console,
    )

    self._logger.info(f"{self.__class__.__name__}: initialized")

  @property
  def log_to_console(self) -> bool:
    return True

  @abstractmethod
  def get_log_dir_name(self) -> str:
    pass

  @abstractmethod
  def get_log_file_template(self) -> str:
    pass

  def info(self, message: str) -> None:
    self._logger.info(message)

  def warning(self, message: str, exc_info: ExcInfoType = None) -> None:
    self._logger.warning(message, exc_info = exc_info)

  def error(self, message: str, exc_info: ExcInfoType = None) -> None:
    self._logger.error(message, exc_info = exc_info)

  def exception(self, message: str) -> None:
    self._logger.exception(message)

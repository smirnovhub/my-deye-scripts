import os

from common.utils.env_utils import EnvUtils
from common.utils.log_utils import LogUtils
from deye_telebot.src.telebot_constants import TelebotConstants

class AppLogger:
  def __init__(self) -> None:
    log_name = EnvUtils.get_log_name()
    dir_name = TelebotConstants.data_dir.format(log_name)
    log_dir_name = os.path.join(dir_name, "logs")

    self._logger = LogUtils.setup_hourly_overwrite_file_logger(
      log_dir = log_dir_name,
      log_file_template = "telebot-{0}.log",
    )

    self._logger.info(f"{self.__class__.__name__}: initialized")

  def info(self, message: str) -> None:
    self._logger.info(message)

  def warning(self, message: str) -> None:
    self._logger.warning(message)

  def error(self, message: str) -> None:
    self._logger.error(message)

  def exception(self, message: str) -> None:
    self._logger.exception(message)

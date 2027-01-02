import os

from common.utils.app_logger import AppLogger
from common.utils.env_utils import EnvUtils
from deye_telebot.src.telebot_constants import TelebotConstants

class TelebotAppLogger(AppLogger):
  def get_log_dir_name(self) -> str:
    log_name = EnvUtils.get_log_name()
    dir_name = TelebotConstants.data_dir.format(log_name)
    return os.path.join(dir_name, "logs")

  def get_log_file_template(self) -> str:
    return "telebot-{0}.log"

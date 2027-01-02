from common.utils.app_logger import AppLogger, ExcInfoType

class EmptyAppLogger(AppLogger):
  def __init__(self) -> None:
    pass

  def get_log_dir_name(self) -> str:
    return ""

  def get_log_file_template(self) -> str:
    return ""

  def info(self, message: str) -> None:
    pass

  def warning(self, message: str, exc_info: ExcInfoType = None) -> None:
    pass

  def error(self, message: str, exc_info: ExcInfoType = None) -> None:
    pass

  def exception(self, message: str) -> None:
    pass

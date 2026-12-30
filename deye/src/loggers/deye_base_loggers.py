from typing import List, Optional
from abc import ABC, abstractmethod

from deye.src.deye_system_type import DeyeSystemType
from deye.src.loggers.deye_logger import DeyeLogger

class DeyeBaseLoggers(ABC):
  @property
  @abstractmethod
  def master(self) -> DeyeLogger:
    pass

  @property
  @abstractmethod
  def slaves(self) -> List[DeyeLogger]:
    pass

  @property
  @abstractmethod
  def remote_cache_server(self) -> str:
    pass

  @property
  def loggers(self) -> List[DeyeLogger]:
    return [self.master] + self.slaves

  @property
  def count(self) -> int:
    return len(self.loggers)

  @property
  def is_test_loggers(self) -> bool:
    for logger in self.loggers:
      if logger.address != "127.0.0.1":
        return False
    return True

  def get_logger_by_name(self, name: str) -> Optional[DeyeLogger]:
    for logger in self.loggers:
      if logger.name == name:
        return logger
    return None

  @property
  def system_type(self) -> DeyeSystemType:
    return DeyeSystemType.multi_inverter if self.count > 1 else DeyeSystemType.single_inverter

  @property
  def accumulated_registers_prefix(self) -> str:
    return "all"

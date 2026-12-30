import logging

from typing import Any, Dict, List
from abc import ABC, abstractmethod

from deye.src.loggers.deye_logger import DeyeLogger
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.solarman.cache.deye_register_cache_hit_rate import DeyeRegisterCacheHitRate

class DeyeRegistersHolder(ABC):
  def __init__(
    self,
    loggers: List[DeyeLogger],
    **kwargs: Any,
  ) -> None:
    self._registers: Dict[str, DeyeRegisters] = {}
    self._loggers = loggers
    self._log = logging.getLogger()
    self._all_loggers = DeyeLoggers()
    self._socket_timeout = kwargs.get("socket_timeout", 10)

  @property
  def inverters_count(self) -> int:
    return len(self._loggers)

  @property
  def all_registers(self) -> Dict[str, DeyeRegisters]:
    return self._registers

  @property
  def master_registers(self) -> DeyeRegisters:
    return self._registers[self._all_loggers.master.name]

  @property
  def accumulated_registers(self) -> DeyeRegisters:
    return self._registers[self._all_loggers.accumulated_registers_prefix]

  @property
  @abstractmethod
  def cache_hit_rates(self) -> Dict[str, DeyeRegisterCacheHitRate]:
    pass

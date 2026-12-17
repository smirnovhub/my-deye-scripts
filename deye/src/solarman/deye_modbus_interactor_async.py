import random
import time
import asyncio

from typing import Dict

from deye.src.loggers.deye_logger import DeyeLogger
from deye.src.solarman.cache.deye_register_cache_data import DeyeRegisterCacheData
from deye.src.solarman.cache.deye_register_cache_hit_rate import DeyeRegisterCacheHitRate
from deye.src.solarman.cache.deye_registers_base_cache_manager_async import DeyeRegistersBaseCacheManagerAsync
from deye.src.solarman.cache.deye_registers_local_cache_manager_async import DeyeRegistersLocalCacheManagerAsync
from deye.src.solarman.cache.deye_registers_remote_cache_manager_async import DeyeRegistersRemoteCacheManagerAsync
from deye.src.solarman.deye_modbus_interactor import DeyeModbusInteractor
from deye.src.solarman.deye_modbus_solarman_async import DeyeModbusSolarmanAsync
from deye.src.utils.deye_utils import DeyeUtils

class DeyeModbusInteractorAsync(DeyeModbusInteractor):
  # To make mypy happy
  _registers: Dict[int, DeyeRegisterCacheData]

  def __init__(
    self,
    logger: DeyeLogger,
    wait_bg_tasks: bool = False,
    **kwargs,
  ):
    super().__init__(
      logger = logger,
      **kwargs,
    )

    self._solarman = DeyeModbusSolarmanAsync(logger, **kwargs)
    self._wait_bg_tasks = wait_bg_tasks

    # Initialize cache manager
    self._cache_manager: DeyeRegistersBaseCacheManagerAsync
    if self._loggers.remote_cache_server:
      self._cache_manager = DeyeRegistersRemoteCacheManagerAsync(
        name = self._logger.name,
        serial = self._logger.serial,
        remote_cache_server = self._loggers.remote_cache_server,
      )
    else:
      self._cache_manager = DeyeRegistersLocalCacheManagerAsync(
        name = self._logger.name,
        serial = self._logger.serial,
      )

  async def is_cache_available(self) -> bool:
    return await self._cache_manager.is_cache_available()

  async def process_enqueued_registers(self) -> None:
    if not self._registers:
      return

    if self._default_caching_time < 1:
      # Do NOT use any caching on read
      self._registers = await self._read_from_inverter(self._registers)

      if self._can_cache():
        await self._cache_manager.save_to_cache(registers_to_save = self._registers)
      return

    cached_registers: Dict[int, DeyeRegisterCacheData] = {}

    if self._can_cache():
      cached_registers = await self._cache_manager.get_cached_registers(
        registers_to_check = self._registers,
        current_ts = time.time(),
      )
    else:
      # Reset cache during the last and first 5 minutes of the day
      if self._verbose:
        self._log.info(f'{self.name} resetting cache because midnight...')
      await self.reset_cache()

    if self._verbose:
      registers_caching_time = {addr: reg.caching_time for addr, reg in self._registers.items()}
      self._log.info(f'{self.name} registers cache times: {registers_caching_time}')
      cached_data_map = {addr: reg.values for addr, reg in cached_registers.items()}
      self._log.info(f'{self.name} cached registers: {cached_data_map}')

    # Create a new dictionary containing only registers NOT found in cache
    uncached_registers = {addr: val for addr, val in self._registers.items() if addr not in cached_registers}

    if self._verbose:
      self._log.info(f'{self.name} uncached registers: {list(uncached_registers.keys())}')

    if uncached_registers:
      polled_registers = await self._read_from_inverter(uncached_registers)

      if self._can_cache():
        await self._cache_manager.save_to_cache(registers_to_save = polled_registers)
      self._registers = {**cached_registers, **polled_registers}
    else:
      self._registers = cached_registers

    if self._wait_bg_tasks:
      delay = 0.0
    else:
      delay = random.uniform(0.5, 1.5)

    got_from_cache = sum(item.quantity for item in cached_registers.values())
    got_from_inverter = sum(item.quantity for item in uncached_registers.values())

    async def delayed_update() -> None:
      # Wait for the random delay before updating cache hit rate
      await asyncio.sleep(delay)
      await self._update_cache_hit_rate(
        got_from_cache = got_from_cache,
        got_from_inverter = got_from_inverter,
      )

    # Launch the update in the background without blocking the current flow
    if self._can_cache():
      task = asyncio.create_task(delayed_update())
      if self._wait_bg_tasks:
        await task

  async def _update_cache_hit_rate(
    self,
    got_from_cache: int,
    got_from_inverter: int,
  ) -> None:
    try:
      self._cache_hit_rate = await self._cache_manager.update_cache_hit_rate(
        got_from_cache = got_from_cache,
        got_from_inverter = got_from_inverter,
      )
    except Exception as e:
      self._log.error(f"Failed to update cache hit rate: {e}", exc_info = True)

  async def _read_from_inverter(
    self,
    registers: Dict[int, DeyeRegisterCacheData],
  ) -> Dict[int, DeyeRegisterCacheData]:
    """Reads registers from inverter and returns a NEW dictionary with NEW objects."""
    if not registers:
      return {}

    groups = self._get_register_groups(registers)

    results: Dict[int, DeyeRegisterCacheData] = {}

    try:
      for group in groups:
        start = group[0].address

        # Calculate the furthest point covered by any register in this group
        max_end = max(reg.address + reg.quantity for reg in group)
        count = max_end - start

        data = await self._solarman.read_holding_registers(address = start, quantity = count)
        current_ts = time.time() # Should be exact after read_holding_registers() call

        if len(data) != count:
          raise RuntimeError(f'{self.name}: expected to read {count} values '
                             f'at address {start}, but got {len(data)}')

        for reg in group:
          offset = reg.address - start
          results[reg.address] = DeyeRegisterCacheData(
            address = reg.address,
            quantity = reg.quantity,
            caching_time = reg.caching_time,
            read_ts = current_ts,
            values = data[offset:offset + reg.quantity],
          )
    except Exception as e:
      raise DeyeUtils.get_reraised_exception(e, f'{self.name}: error while reading registers') from e
    finally:
      await self._solarman.disconnect()

    self._log.info(f"{self.name} got {DeyeUtils.get_quantity(results)} registers "
                   f"from inverter {DeyeUtils.get_values_as_str(results)}")

    return results

  async def write_registers_to_inverter(self) -> None:
    if not self._registers_to_write:
      return

    try:
      for reg in self._registers_to_write.values():
        result = await self._solarman.write_multiple_holding_registers(reg.address, reg.values)
        current_ts = time.time() # Should be exact after write_multiple_holding_registers() call

        self._log.info(f'{self.name} wrote register at address {reg.address} with data {reg.values} to inverter')

        if result != len(reg.values):
          raise RuntimeError(f'{self.name}: expected to write {len(reg.values)} values '
                             f'at address {reg.address}, but wrote {result}')

        # Update the local dictionary with the new object
        # This ensures subsequent reads within this session get the new value
        self._registers[reg.address] = reg

        updated_reg = DeyeRegisterCacheData(
          address = reg.address,
          quantity = reg.quantity,
          caching_time = reg.caching_time,
          read_ts = current_ts,
          values = reg.values,
        )

        # Remove saved registers from the cache to prevent desynchronization between
        # the cache and the inverter. These registers will be fetched directly
        # from the inverter during the next read cycle.
        await self._cache_manager.remove_from_cache(registers_to_remove = {reg.address: updated_reg})

      self._registers_to_write.clear()
    except Exception as e:
      raise DeyeUtils.get_reraised_exception(e, f'{self.name}: error while writing registers') from e
    finally:
      await self._solarman.disconnect()

  async def get_cache_hit_rate(self) -> DeyeRegisterCacheHitRate:
    self._cache_hit_rate = await self._cache_manager.get_cache_hit_rate()
    return self._cache_hit_rate

  async def reset_cache(self) -> None:
    self._cache_hit_rate = DeyeRegisterCacheHitRate.zero()
    await asyncio.gather(
      self._cache_manager.reset_cache(),
      self._cache_manager.reset_cache_hit_rate(),
    )

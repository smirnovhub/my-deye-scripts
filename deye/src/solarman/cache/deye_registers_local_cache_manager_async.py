import os

from typing import IO, Any, Optional
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from common.exceptions.lock_exceptions import DeyeLockNotHeldException
from common.locker.deye_file_lock import DeyeFileLock
from deye.src.solarman.cache.deye_register_cache_hit_rate import DeyeRegisterCacheHitRate
from deye.src.solarman.cache.deye_registers_base_cache_manager_async import DeyeRegistersBaseCacheManagerAsync
from deye.src.utils.deye_utils import DeyeUtils

# -----------------------------------------------------
# Class for caching register data locally in JSON files
# -----------------------------------------------------
class DeyeRegistersLocalCacheManagerAsync(DeyeRegistersBaseCacheManagerAsync):
  def __init__(
    self,
    name: str,
    serial: int,
  ) -> None:
    super().__init__(
      name = name,
      serial = serial,
    )

    cache_path = DeyeFileLock.lock_path
    self._cache_filename = os.path.join(cache_path, f"registers-cache-{self._name}-{self._serial}.json")
    self._active_file: Optional[IO[Any]] = None

    # Ensure cache directory exists
    DeyeUtils.ensure_dir_exists(cache_path, mode = 0o777)
    # Ensure cache file exists
    DeyeUtils.ensure_file_exists(self._cache_filename, mode = 0o666)

    self._logger.warning("PLEASE USE REMOTE CACHE MANAGER INSTEAD!")
    self._logger.info(f"{self._name} {self.__class__.__name__} initialized")
    self._logger.info(f"Local cache file name: {self._cache_filename}")

  @asynccontextmanager
  async def _shared_lock_context(self) -> AsyncGenerator[None, None]:
    async with self._lock_internal("r", DeyeFileLock.LOCK_SH):
      yield

  @asynccontextmanager
  async def _exclusive_lock_context(self) -> AsyncGenerator[None, None]:
    async with self._lock_internal("a+", DeyeFileLock.LOCK_EX):
      yield

  @asynccontextmanager
  async def _lock_internal(self, mode: str, lock_type: int) -> AsyncGenerator[None, None]:
    f = open(self._cache_filename, mode, encoding = "utf-8")
    try:
      await DeyeFileLock.flock_async(f, lock_type)
      self._active_file = f
      yield
    finally:
      self._active_file = None
      try:
        DeyeFileLock.flock(f, DeyeFileLock.LOCK_UN)
      finally:
        f.close()

  async def _get_json(self) -> str:
    """
    Used for general data retrieval.
    Fetches the current state of the cache to be used for reading and displaying data.
    """
    f = self._active_file
    if not f:
      raise DeyeLockNotHeldException(f"{type(self).__name__}: "
                                     "read_json() must be called within a lock context")

    f.seek(0)
    return f.read()

  async def _read_json(self) -> str:
    """
    Used specifically for the read-before-write cycle.
    Fetches existing data to merge with new updates. Can be overridden to return
    an empty string if the storage backend (e.g., a smart server) handles merging automatically.
    In this case _get_json() and _read_json() have the same implementation because local file storage requires read-modify-write cycle.
    """
    return await self._get_json()

  async def _save_json(self, json_string: str) -> None:
    f = self._active_file
    if not f:
      raise DeyeLockNotHeldException(f"{type(self).__name__}: "
                                     "save_json() must be called within a lock context")

    # Clear file and save updated structure
    f.seek(0)
    f.truncate(0)

    # Write the new JSON string to the file
    f.write(json_string)

    # Flush to physical storage
    f.flush()

  async def _reset(self) -> None:
    f = self._active_file
    if not f:
      raise DeyeLockNotHeldException(f"{type(self).__name__}: "
                                     "save_json() must be called within a lock context")
    # Clear file
    f.seek(0)
    f.truncate(0)

    # Flush to physical storage
    f.flush()

  async def is_cache_available(self) -> bool:
    """
    Check if the cache is available.

    This method verifies whether the cache is currently available for use.

    Returns:
      bool: True if cache is available for use or False if not available
    """
    return True

  async def get_cache_hit_rate(self) -> DeyeRegisterCacheHitRate:
    self._logger.warning("%s: cache hit rate read is not supported", self._name)
    return DeyeRegisterCacheHitRate.zero()

  async def update_cache_hit_rate(
    self,
    got_from_cache: int,
    got_from_inverter: int,
  ) -> DeyeRegisterCacheHitRate:
    self._logger.warning("%s: cache hit rate update is not supported", self._name)
    return DeyeRegisterCacheHitRate.zero()

  async def reset_cache_hit_rate(self) -> None:
    self._logger.warning("%s: cache hit rate reset is not supported", self._name)

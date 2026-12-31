import re
import sys
import time
import asyncio
import logging
import unittest

from pathlib import Path
from datetime import timedelta

current_path = Path(__file__).resolve().parent
parent_path = current_path.parent.parent

sys.path.append(str(parent_path))
sys.path.append(str(parent_path / "deye_storage"))

from modules.common_modules import setup_modules

setup_modules()

from common.utils.http_session_singleton_async import HttpSessionSingletonAsync
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.solarman.cache.deye_register_cache_data import DeyeRegisterCacheData
from deye.src.solarman.cache.deye_registers_remote_cache_manager_async import DeyeRegistersRemoteCacheManagerAsync
from deye.src.utils.deye_utils import DeyeUtils
from deye_tests.src.deye_test_utils import DeyeTestUtils
from deye_tests.src.deye_test_utils import GitHubGroupTestResult

def get_safe_file_name(string: str) -> str:
  return re.sub(r"[^a-zA-Z0-9-]+", "-", string).strip("-")

BASE_URL = f"http://{DeyeTestUtils.storage_server_host}:{DeyeTestUtils.storage_server_port}"
CACHE_URL = f"{BASE_URL}/cache"

test_inverter_name = get_safe_file_name("test_inverter")
test_inverter_serial = 1234567

logging.basicConfig(
  level = logging.INFO,
  format = "[%(asctime)s.%(msecs)03d] [%(levelname)s] %(message)s",
  datefmt = DeyeUtils.time_format_str,
)

log = logging.getLogger()

class TestDeyeRegistersRemoteCacheManagerAsync(unittest.IsolatedAsyncioTestCase):
  async def asyncSetUp(self) -> None:
    # The base endpoint for the cache server
    self.cache_manager = DeyeRegistersRemoteCacheManagerAsync(
      test_inverter_name,
      test_inverter_serial,
      CACHE_URL,
    )

    # This will now fail the test suite immediately if the server is down
    # as reset_cache() will raise an exception.
    try:
      await self.cache_manager.reset_cache()
    except Exception as e:
      self.fail(f"Failed to reset cache before test: {e}")

    # Shared test data
    self.reg_100 = DeyeRegisterCacheData(
      address = 100,
      quantity = 1,
      caching_time = timedelta(seconds = 60),
      values = [123],
      read_ts = time.time(),
    )

    self.reg_100_json = {self.reg_100.address: self.reg_100}

  async def asyncTearDown(self) -> None:
    await HttpSessionSingletonAsync.close_session()

  async def test_endpoint_construction(self) -> None:
    """
    LOGIC: Verify that the manager correctly appends the inverter name to the URL.
    """
    expected_url = f"{CACHE_URL}/{test_inverter_name}-{test_inverter_serial}"
    self.assertEqual(self.cache_manager._inverter_cache_endpoint, expected_url)

  async def test_remote_save_and_retrieve_integrity(self) -> None:
    """
    LOGIC: Ensure data sent via POST is retrievable via GET and maintains integrity.
    """
    # Save data to remote server
    await self.cache_manager.save_to_cache(self.reg_100_json)

    # Retrieve data
    # Base class calls _get_json() which should return the data we just saved
    results = await self.cache_manager.get_cached_registers(
      registers_to_check = self.reg_100_json,
      current_ts = time.time(),
    )

    self.assertIn(self.reg_100.address, results)
    self.assertEqual(results[self.reg_100.address].values, self.reg_100.values)
    self.assertEqual(results[self.reg_100.address].address, self.reg_100.address)

  async def test_remote_404_as_empty_cache(self) -> None:
    """
    EDGE CASE: Verify that HTTP 404 from server is handled as "no data"
    rather than a crash, returning an empty dictionary.
    """
    # Manager for an inverter that definitely has no data yet
    ghost_manager = DeyeRegistersRemoteCacheManagerAsync("UnknownInverter", 6263423454, CACHE_URL)

    # Should not raise exception, should return empty dict
    results = await ghost_manager.get_cached_registers(
      registers_to_check = self.reg_100_json,
      current_ts = time.time(),
    )

    self.assertEqual(results, {})

  async def test_remote_ttl_enforcement_mixed_data(self) -> None:
    """
    BASE LOGIC: Verify that only expired registers are filtered out,
    while valid ones remain in the result.
    """
    # Prepare 3 registers:
    # Reg 500: Short TTL (1s) -> should expire
    # Reg 600: Long TTL (30s) -> should stay
    # Reg 700: Long TTL (60s) -> should stay
    short_ttl_reg = DeyeRegisterCacheData(
      address = 500,
      quantity = 1,
      caching_time = timedelta(seconds = 1),
      values = [555],
      read_ts = time.time(),
    )

    long_ttl_reg1 = DeyeRegisterCacheData(
      address = 600,
      quantity = 3,
      caching_time = timedelta(seconds = 30),
      values = [666, 777, 100],
      read_ts = time.time(),
    )

    long_ttl_reg2 = DeyeRegisterCacheData(
      address = 700,
      quantity = 2,
      caching_time = timedelta(seconds = 60),
      values = [888, 999],
      read_ts = time.time(),
    )

    registers_map = {
      short_ttl_reg.address: short_ttl_reg,
      long_ttl_reg1.address: long_ttl_reg1,
      long_ttl_reg2.address: long_ttl_reg2,
    }

    # Save all to remote cache
    await self.cache_manager.save_to_cache(registers_map)

    # Verify they all exist initially
    res_initial = await self.cache_manager.get_cached_registers(
      registers_to_check = registers_map,
      current_ts = time.time(),
    )

    self.assertEqual(len(res_initial), 3, "Initially all 3 registers should be in cache")

    # Wait for the short TTL to expire (TTL=1, wait 3s for stability)
    await asyncio.sleep(3)

    # Retrieve again
    res_after = await self.cache_manager.get_cached_registers(
      registers_to_check = registers_map,
      current_ts = time.time(),
    )

    # Assertions
    self.assertEqual(len(res_after), 2, "Only 2 registers should remain after partial expiration")
    self.assertNotIn(short_ttl_reg.address, res_after, "Register 500 should be filtered out (expired)")
    self.assertIn(long_ttl_reg1.address, res_after, "Register 600 should still be in cache")
    self.assertIn(long_ttl_reg2.address, res_after, "Register 700 should still be in cache")

    # Verify values of remaining registers
    self.assertEqual(res_after[long_ttl_reg1.address].values, long_ttl_reg1.values)
    self.assertEqual(res_after[long_ttl_reg2.address].values, long_ttl_reg2.values)

  async def test_remote_server_side_merge(self) -> None:
    """
    LOGIC: Verify that multiple saves result in merged data on the server.
    Since _read_json is empty, we rely entirely on server's dict.update().
    """
    # Save first register
    reg1 = DeyeRegisterCacheData(
      address = 101,
      quantity = 1,
      caching_time = timedelta(seconds = 60),
      values = [563],
      read_ts = time.time(),
    )

    await self.cache_manager.save_to_cache({reg1.address: reg1})

    # Save second register separately
    reg2 = DeyeRegisterCacheData(
      address = 102,
      quantity = 1,
      caching_time = timedelta(seconds = 60),
      values = [154],
      read_ts = time.time(),
    )

    await self.cache_manager.save_to_cache({reg2.address: reg2})

    # Request both - server should have merged them
    results = await self.cache_manager.get_cached_registers(
      registers_to_check = {
        reg1.address: reg1,
        reg2.address: reg2,
      },
      current_ts = time.time(),
    )

    self.assertEqual(len(results), 2)
    self.assertEqual(results[reg1.address].values, reg1.values)
    self.assertEqual(results[reg2.address].values, reg2.values)

  async def test_remote_stale_data_not_overwriting_new_on_server(self) -> None:
    """
    LOGIC: Verify that older data (by read_ts) does not overwrite newer data on the server.
    This relies on the server-side deep_merge logic using 'reg_ts'.
    """
    address = 200
    now = time.time()

    # Save "Fresh" data
    fresh_reg = DeyeRegisterCacheData(
      address = address,
      quantity = 1,
      caching_time = timedelta(seconds = 60),
      values = [999], # Newer value
      read_ts = now,
    )

    await self.cache_manager.save_to_cache({address: fresh_reg})

    # Attempt to save "Stale" data for the same address
    stale_reg = DeyeRegisterCacheData(
      address = address,
      quantity = 1,
      caching_time = timedelta(seconds = 60),
      values = [111], # Older value
      read_ts = now - 100, # 100 seconds in the past
    )
    await self.cache_manager.save_to_cache({address: stale_reg})

    # Retrieve and verify
    results = await self.cache_manager.get_cached_registers(
      registers_to_check = {address: fresh_reg},
      current_ts = time.time(),
    )

    self.assertEqual(results[address].values, [999])

  async def test_remote_equal_timestamp_not_overwriting(self) -> None:
    """
    LOGIC: Verify that data with the same timestamp is ignored by the server
    to prevent redundant writes.
    """
    address = 300
    ts = time.time()

    # Initial save
    reg_v1 = DeyeRegisterCacheData(
      address = address,
      quantity = 1,
      caching_time = timedelta(seconds = 60),
      values = [10],
      read_ts = ts,
    )
    await self.cache_manager.save_to_cache({address: reg_v1})

    # Save same timestamp but different value
    reg_v2 = DeyeRegisterCacheData(
      address = address,
      quantity = 1,
      caching_time = timedelta(seconds = 60),
      values = [20],
      read_ts = ts, # Exact same timestamp
    )
    await self.cache_manager.save_to_cache({address: reg_v2})

    # Retrieve and verify
    results = await self.cache_manager.get_cached_registers(
      registers_to_check = {address: reg_v1},
      current_ts = time.time(),
    )

    self.assertEqual(results[address].values, [10])

  async def test_remote_mixed_freshness_in_batch(self) -> None:
    """
    LOGIC: Verify that in a batch update, fresh registers are updated
    while stale ones in the same dictionary are ignored.
    """
    now = time.time()

    # Pre-populate server with initial data
    initial_map = {
      401:
      DeyeRegisterCacheData(
        address = 401,
        quantity = 1,
        caching_time = timedelta(seconds = 60),
        values = [1],
        read_ts = now,
      ),
      402:
      DeyeRegisterCacheData(
        address = 402,
        quantity = 1,
        caching_time = timedelta(seconds = 60),
        values = [2],
        read_ts = now,
      ),
    }
    await self.cache_manager.save_to_cache(initial_map)

    # Batch update: 401 is fresh, 402 is stale
    batch_update = {
      401:
      DeyeRegisterCacheData(
        address = 401,
        quantity = 1,
        caching_time = timedelta(seconds = 60),
        values = [100],
        read_ts = now + 10, # Newer
      ),
      402:
      DeyeRegisterCacheData(
        address = 402,
        quantity = 1,
        caching_time = timedelta(seconds = 60),
        values = [200],
        read_ts = now - 10, # Older
      ),
    }
    await self.cache_manager.save_to_cache(batch_update)

    # Retrieve all
    results = await self.cache_manager.get_cached_registers(
      registers_to_check = batch_update,
      current_ts = time.time(),
    )

    self.assertEqual(results[401].values, [100])
    self.assertEqual(results[402].values, [2])

if __name__ == "__main__":
  DeyeTestUtils.setup_test_environment(log_name = Path(__file__).stem)
  DeyeTestUtils.turn_on_remote_cache()

  if not DeyeLoggers().is_test_loggers:
    log.error("ERROR: your loggers are not test loggers")
    sys.exit(1)

  suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestDeyeRegistersRemoteCacheManagerAsync)

  with DeyeTestUtils.storage_server(log):
    result = unittest.TextTestRunner(
      stream = sys.stdout,
      verbosity = 2,
      resultclass = GitHubGroupTestResult,
    ).run(suite)

  sys.exit(0 if result.wasSuccessful() else 1)

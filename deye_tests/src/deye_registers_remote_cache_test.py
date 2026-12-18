import os
import sys
import asyncio
import random
import logging

from pathlib import Path

current_path = Path(__file__).parent.resolve()
parent_path = current_path.parent.parent

os.chdir(current_path)
sys.path.append(str(parent_path))
sys.path.append(str(parent_path / "deye_storage"))

from modules.common_modules import setup_modules

setup_modules()

from deye.src.utils.deye_utils import DeyeUtils
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye_tests.src.deye_test_utils import DeyeTestUtils
from deye_tests.src.deye_registers_cache_test_base import main_test_write_logic
from deye_tests.src.deye_registers_cache_test_base import main_test_read_logic

async def main():
  DeyeTestUtils.setup_test_environment(log_name = Path(__file__).stem)
  DeyeTestUtils.turn_on_remote_cache()

  logging.basicConfig(
    level = logging.INFO,
    format = "[%(asctime)s.%(msecs)03d] [%(levelname)s] %(message)s",
    datefmt = DeyeUtils.time_format_str,
  )

  log = logging.getLogger()
  loggers = DeyeLoggers()

  if not loggers.is_test_loggers:
    log.error('ERROR: your loggers are not test loggers')
    sys.exit(1)

  logger = random.choice(loggers.loggers)

  with DeyeTestUtils.storage_server():
    async with DeyeTestUtils.solarman_server(logger) as server:
      await main_test_read_logic(
        server = server,
        logger = logger,
        log = log,
      )

  with DeyeTestUtils.storage_server():
    async with DeyeTestUtils.solarman_server(loggers.master) as server:
      await main_test_write_logic(
        server = server,
        logger = loggers.master,
        log = log,
      )

if __name__ == "__main__":
  asyncio.run(main())

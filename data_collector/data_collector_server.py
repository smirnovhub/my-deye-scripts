import sys
import asyncio
import logging
import traceback
import signal

from pathlib import Path
from datetime import datetime, timedelta
from types import FrameType
from typing import Optional

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent))

from modules.common_modules import setup_modules

setup_modules()

from common.utils.async_ticker import AsyncTicker
from common.utils.common_utils import CommonUtils
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync
from common.utils.log_utils import LogUtils
from common.utils.telegram_send_message_async import TelegramAsync
from data_collector.src.data_collector import DataCollector
from data_collector.src.data_collector_config import DataCollectorConfig
from deye.src.utils.deye_utils import DeyeUtils

config = DataCollectorConfig()

LOG_DIR = f"data/{config.LOG_NAME}"

logger = LogUtils.setup_hourly_overwrite_file_logger(
  log_dir = LOG_DIR,
  log_file_template = "data-collector-{0}.log",
)

try:
  collector = DataCollector(config)
except Exception:
  logger.exception("Failed to initialize DataCollector")
  raise

last_success = datetime.now()
last_notification = datetime.now()

async def run_ticker(ticker: AsyncTicker) -> None:
  """Wrapper to run the AsyncTicker and handle CancelledError"""
  global last_success, last_notification

  try:
    async for _ in ticker:
      try:
        await collector.main_logic(logger = logger)
        last_success = datetime.now()
      except Exception:
        callstack = traceback.format_exc()
        logger.error(f"Error during task execution: {callstack}")

        try:
          now = datetime.now()
          last_success_delta = (now - last_success).total_seconds() / 60
          last_notification_delta = (now - last_notification).total_seconds() / 60

          if last_success_delta >= config.CONN_LOST_NOTIFY_AFTER_MINUTES and \
              last_notification_delta >= config.CONN_LOST_NOTIFY_INTERVAL_MINUTES:
            last_notification = now
            last_success_delta_str = DeyeUtils.format_timedelta(now - last_success)
            message = (f"{CommonUtils.large_red_circle_emoji} data collector: unable to retrieve "
                       f"data for the last {last_success_delta_str}")
            await TelegramAsync.send_private_telegram_message(message)
        except Exception as e:
          logger.error(f"Error during sending telegram notification: {e}")

  except asyncio.CancelledError:
    logger.info("Ticker task received CancelledError")
    raise
  finally:
    logger.info("Ticker task finished")

async def main() -> None:
  ticker = AsyncTicker(
    period = timedelta(seconds = config.DATA_COLLECTING_INTERVAL_SEC),
    align_with_period = True,
  )

  await collector.save_thresholds(logger)

  ticker_task = asyncio.create_task(run_ticker(ticker))

  # Stop event flag
  stop_event = asyncio.Event()

  def _signal_handler(signum: int, frame: Optional[FrameType]) -> None:
    logger.info(f"Signal {signum} received, shutting down...")
    stop_event.set()
    ticker.stop()

  # Register signals for graceful shutdown
  signal.signal(signal.SIGINT, _signal_handler)
  signal.signal(signal.SIGTERM, _signal_handler)

  logger.info("Data collector server started.")
  config.print_config(logger)
  logger.info("-------------------------------------")
  config.validate_or_exit(logger)

  try:
    # Main loop is waiting for stop event
    await stop_event.wait()
  finally:
    logger.info("Stopping ticker...")
    ticker_task.cancel()
    await asyncio.gather(ticker_task, return_exceptions = True)

    await HttpSessionSingletonAsync.close_session()

    logger.info("Data collector server stopped.")
    logger.info("-------------------------------------")

    for handler in logging.getLogger().handlers:
      handler.flush()

    sys.stdout.flush()
    sys.stderr.flush()

if __name__ == "__main__":
  config.print_usage(logger)
  try:
    asyncio.run(main())
  except KeyboardInterrupt:
    logger.info("KeyboardInterrupt caught, exiting...")

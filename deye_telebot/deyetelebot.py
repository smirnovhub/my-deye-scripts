import os
import sys
import asyncio
import logging
import signal
import traceback

from pathlib import Path

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent))

from modules.common_modules import setup_modules

setup_modules()

from telebot import asyncio_helper
from telebot.async_telebot import AsyncTeleBot

# Should be first in imports list to make possible
# to send error messages if some import fails
from common.utils.common_utils import CommonUtils
from common.utils.env_utils import EnvUtils
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync
from common.utils.log_utils import LogUtils
from common.utils.telegram_send_message_async import TelegramAsync
from deye_telebot.src.telebot_utils import TelebotUtils
from deye_telebot.src.test.testable_telebot import TestableTelebot

async def main() -> None:
  dir_name = TelebotUtils.get_data_dir()
  log_dir_name = os.path.join(dir_name, "logs")

  logger = LogUtils.setup_hourly_overwrite_file_logger(
    log_dir = log_dir_name,
    log_file_template = "telebot-{0}.log",
  )

  async def graceful_shutdown() -> None:
    # Log signal receipt
    logger.info("Telebot is going down...")

    try:
      # Send a final message synchronously
      await TelegramAsync.send_private_telegram_message(f"{CommonUtils.large_yellow_circle_emoji} "
                                                        "Telebot is going down...")
    except Exception:
      # Log error if message fails
      logger.exception("Failed to send goodbye message")

    try:
      await HttpSessionSingletonAsync.close_session()
    except Exception:
      logger.exception("Failed to close async session")

    for handler in logging.getLogger().handlers:
      handler.flush()

    sys.stdout.flush()
    sys.stderr.flush()

    # Stop the event loop and exit
    loop = asyncio.get_event_loop()
    loop.stop()

  # Register signals within the asyncio loop
  loop = asyncio.get_event_loop()

  def handle_exit() -> None:
    asyncio.create_task(graceful_shutdown())

  try:
    for sig in (signal.SIGINT, signal.SIGTERM):
      loop.add_signal_handler(sig, handle_exit)
  except Exception:
    logger.exception("An error on add_signal_handler()")

  logger.info("Telebot is starting...")

  try:
    from deye_telebot.mytelebot import MyTelebot

    asyncio_helper.RETRY_ON_ERROR = True

    if EnvUtils.is_tests_on():
      test_token = EnvUtils.get_telegram_bot_api_test_token()
      test_bot = TestableTelebot(test_token)

      test_telebot = MyTelebot(
        bot = test_bot,
        logger = logger,
      )

      await test_telebot.initialize()
      await test_telebot.run_tests()

      try:
        await test_bot.close_session()
        await HttpSessionSingletonAsync.close_session()
      except Exception:
        logger.exception("Failed to close async session")

      for handler in logging.getLogger().handlers:
        handler.flush()

      sys.stdout.flush()
      sys.stderr.flush()

      sys.exit(0)

    await TelegramAsync.send_private_telegram_message(
      f"{CommonUtils.clock_face_two_oclock_emoji} Telebot is starting...")

    token = EnvUtils.get_telegram_bot_api_token()
    bot = AsyncTeleBot(token = token)

    telebot = MyTelebot(
      bot = bot,
      logger = logger,
    )

    await telebot.initialize()

    # Non-blocking infinity polling
    await bot.infinity_polling()

  except Exception as e:
    if not EnvUtils.is_tests_on():
      stack_trace = TelebotUtils.escape_html(traceback.format_exc()[-2048:])
      await TelegramAsync.send_private_telegram_message(f"{CommonUtils.large_red_circle_emoji} "
                                                        f"Telebot unexpectedly stopped working: {e}\n"
                                                        f"<code>{stack_trace}</code>")
      await asyncio.sleep(60)
    raise

if __name__ == "__main__":
  try:
    asyncio.run(main())
  except (KeyboardInterrupt, SystemExit):
    pass

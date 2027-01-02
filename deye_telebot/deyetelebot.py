import sys
import asyncio
import logging
import signal
import traceback

from pathlib import Path
from dishka import make_async_container

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent))

from modules.common_modules import setup_modules

setup_modules()

from telebot import asyncio_helper
from telebot.async_telebot import AsyncTeleBot

# Should be first in imports list to make possible
# to send error messages if some import fails
from common.utils.app_logger import AppLogger
from common.utils.common_utils import CommonUtils
from common.utils.env_utils import EnvUtils
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync
from common.utils.telegram_send_message_async import TelegramAsync
from deye_telebot.mytelebot import MyTelebot
from deye_telebot.src.di.providers.app_provider import AppProvider
from deye_telebot.src.di.providers.extended_menu_provider import ExtendedMenuProvider
from deye_telebot.src.di.providers.menu_provider import MenuProvider
from deye_telebot.src.di.providers.prod_provider import ProdProvider
from deye_telebot.src.di.providers.test_modules_provider import TestModulesProvider
from deye_telebot.src.telebot_utils import TelebotUtils
from deye_telebot.src.test.testable_telebot import TestableTelebot

async def main() -> None:
  providers = [
    AppProvider(),
    MenuProvider(),
    ExtendedMenuProvider(),
  ]

  if EnvUtils.is_tests_on():
    providers.append(TestModulesProvider())
  else:
    providers.append(ProdProvider())
    await TelegramAsync.send_private_telegram_message(
      f"{CommonUtils.clock_face_two_oclock_emoji} Telebot is starting...")

  container = make_async_container(*providers)

  logger = await container.get(AppLogger)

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
    asyncio_helper.RETRY_ON_ERROR = True

    bot = await container.get(AsyncTeleBot)
    telebot = await container.get(MyTelebot)

    await telebot.initialize()

    if isinstance(bot, TestableTelebot):
      await telebot.run_tests()
    else:
      await bot.infinity_polling()

  except Exception as e:
    if not EnvUtils.is_tests_on():
      stack_trace = TelebotUtils.escape_html(traceback.format_exc()[-2048:])
      await TelegramAsync.send_private_telegram_message(f"{CommonUtils.large_red_circle_emoji} "
                                                        f"Telebot unexpectedly stopped working: {e}\n"
                                                        f"<code>{stack_trace}</code>")
      await asyncio.sleep(60)
    raise
  finally:
    try:
      await container.close()
    except Exception:
      logger.exception("Failed to close Dishka container")

if __name__ == "__main__":
  try:
    asyncio.run(main())
  except (KeyboardInterrupt, SystemExit):
    pass

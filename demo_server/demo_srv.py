import sys
import logging
import signal
import threading

from pathlib import Path
from types import FrameType
from typing import Optional

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent))

from modules.common_modules import setup_modules

setup_modules()

from demo_server.src.solarman_demo_server import SolarmanDemoServer
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.utils.deye_utils import DeyeUtils

logging.basicConfig(
  level = logging.INFO,
  format = "[%(asctime)s.%(msecs)03d] [%(levelname)s] %(message)s",
  datefmt = DeyeUtils.time_format_str,
)

log = logging.getLogger()
loggers = DeyeLoggers()

# if not loggers.is_demo_loggers:
#   log.info('ERROR: your loggers are not demo loggers.')
#   sys.exit(1)

for logger in loggers.loggers:
  server = SolarmanDemoServer(
    name = logger.name,
    address = "0.0.0.0",
    serial = logger.serial,
    port = logger.port,
  )

# Stop flag: A thread-safe way to manage the program's lifecycle
stop_event = threading.Event()

def handle_exit(signum: int, frame: Optional[FrameType]) -> None:
  """
  Signal handler function.
  Triggered when Docker sends SIGTERM or when you press Ctrl+C (SIGINT).
  """
  log.info(f"Received signal {signum}. Shutting down gracefully...")
  # This wakes up the .wait() method in the loop below immediately
  stop_event.set()

# Register the handlers for termination signals
# SIGTERM is sent by 'docker stop'
signal.signal(signal.SIGTERM, handle_exit)
# SIGINT is sent by Ctrl+C
signal.signal(signal.SIGINT, handle_exit)

log.info("Server started. Waiting for termination signal...")

# Main loop: instead of a 'while True', we check the stop_event status
while not stop_event.is_set():
  # wait(1) works like sleep(1), but it is "interruptible".
  # If stop_event.set() is called, this line finishes instantly
  # without waiting for the full second to pass.
  stop_event.wait(1)

log.info("Server stopped.")

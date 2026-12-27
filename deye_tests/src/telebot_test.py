import queue
import sys
import time
import logging
import subprocess
import threading

from queue import Queue
from pathlib import Path
from typing import List, TextIO

current_path = Path(__file__).resolve().parent
parent_path = current_path.parent.parent

sys.path.append(str(parent_path))
sys.path.append(str(parent_path / "deye_storage"))

from modules.common_modules import setup_modules

setup_modules()

from common.utils.env_utils import EnvUtils
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye.src.utils.deye_utils import DeyeUtils
from deye_tests.src.deye_test_utils import DeyeTestUtils

DeyeTestUtils.setup_test_environment(log_name = Path(__file__).stem)

logging.basicConfig(
  level = logging.INFO,
  format = "[%(asctime)s.%(msecs)03d] [%(levelname)s] %(message)s",
  datefmt = DeyeUtils.time_format_str,
)

loggers = DeyeLoggers()
log = logging.getLogger()
start_time = time.time()

token = EnvUtils.get_telegram_bot_api_test_token()
if not token:
  log.error("Telegram bot api test token not found in your environment")
  sys.exit(1)

if not loggers.is_test_loggers:
  log.error("ERROR: your loggers are not test loggers")
  sys.exit(1)

bot_script_path = parent_path / "deye_telebot" / "deyetelebot.py"
if not bot_script_path.is_file():
  log.error(f"Bot script not found: {bot_script_path}")
  sys.exit(1)

commands = [
  sys.executable,
  "-u",
  str(bot_script_path),
]

log.info(f"Command to execute: {commands}")
log.info("Command output:")

# Timeout for test execution in seconds (e.g., 300 seconds / 5 minutes)
TEST_TIMEOUT_SEC = 180

process = subprocess.Popen(
  commands,
  stdout = subprocess.PIPE,
  stderr = subprocess.STDOUT,
  text = True,
  bufsize = 1,
)

output_lines: List[str] = []
output_queue: Queue[str] = Queue()

# Read process output in a background thread to prevent blocking
def read_output(pipe: TextIO, queue: Queue[str]) -> None:
  try:
    for line in iter(pipe.readline, ""):
      queue.put(line)
  finally:
    pipe.close()

reader_thread = threading.Thread(target = read_output, args = (process.stdout, output_queue))
reader_thread.daemon = True
reader_thread.start()

exec_start_time = time.time()

# Stream output in real-time and check for timeout
while True:
  if process.poll() is not None and output_queue.empty():
    break

  if time.time() - exec_start_time > TEST_TIMEOUT_SEC:
    process.kill()
    reader_thread.join()
    log.error(f"Test execution timed out after {TEST_TIMEOUT_SEC} seconds")
    sys.exit(1)

  try:
    line = output_queue.get(timeout = 0.1)
    stripped_line = line.strip()
    if stripped_line:
      log.info(stripped_line)
      output_lines.append(line)
  except queue.Empty:
    continue

output = "".join(output_lines)
str_to_find = DeyeTestHelper.test_success_str.lower()

if str_to_find in output.lower():
  log.info(f"String '{str_to_find}' found. Test is ok")
  log.info(f"Execution time: {round(time.time() - start_time, 3)} sec")
  sys.exit(0)
else:
  log.error(f"String '{str_to_find}' not found. Test failed")
  sys.exit(1)

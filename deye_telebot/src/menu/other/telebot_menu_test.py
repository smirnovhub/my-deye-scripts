import os
import sys
import time
import asyncio
import zipfile
import telebot

from datetime import datetime
from typing import List, TextIO

from common.exceptions.lock_exceptions import DeyeLockAlreadyAcquiredException
from common.exceptions.lock_exceptions import DeyeLockTimeoutException
from common.locker.deye_file_lock import DeyeFileLock
from common.utils.common_utils import CommonUtils
from deye.src.locker.deye_file_locker import DeyeFileLocker
from deye.src.utils.deye_utils import DeyeUtils
from deye_telebot.src.choices.telebot_advanced_choice import AdvancedChoice
from deye_telebot.src.di.context.telebot_menu_context import TelebotMenuContext
from deye_telebot.src.menu.telebot_menu_item import TelebotMenuItem
from deye_telebot.src.menu.telebot_menu_item_handler_async import TelebotMenuItemHandlerAsync
from deye_telebot.src.navigator.buttons.telebot_buttons import ButtonNode
from deye_telebot.src.telebot_progress_message import TelebotProgressMessage
from deye_telebot.src.telebot_utils import TelebotUtils
from deye_telebot.src.test.telebot_test_utils import TelebotTestUtils

class TelebotMenuTest(TelebotMenuItemHandlerAsync):
  def __init__(
    self,
    context: TelebotMenuContext,
    advanced_choice: AdvancedChoice,
    progress_message: TelebotProgressMessage,
  ) -> None:
    super().__init__(context)
    self._advanced_choice = advanced_choice
    self._progress_message = progress_message
    lockfile = os.path.join(DeyeFileLock.lock_path, "teletest.lock")
    self._locker = DeyeFileLocker("teletest", lockfile)
    data_dir = TelebotUtils.get_data_dir()
    self._logs_path = f"{data_dir}/logs"
    self._running_test = "none"
    self._intro_text = "Select test to run:"
    self._tests_base_dir = "../deye_tests/src"
    self._all_tests = "all_tests"

  @property
  def command(self) -> TelebotMenuItem:
    return TelebotMenuItem.test

  async def process_message(self, message: telebot.types.Message) -> None:
    if message.text is None:
      raise ValueError("message.text is None")

    # Acquire lock at the very beginning to prevent opening menu if tests are running
    if not await self.acquire_lock(message.chat.id):
      return

    try:
      DeyeUtils.ensure_dir_exists(self._logs_path)

      tests_scripts = TelebotTestUtils.find_tests(self._tests_base_dir)
      self.remove_logs(tests_scripts)

      pos = message.text.find(" ")
      if message.from_user and pos != -1:
        test_name = message.text[pos + 1:].strip()
        if test_name:
          await self._execute_tests_workflow(
            chat_id = message.chat.id,
            test_name = test_name,
            tests_scripts = tests_scripts,
          )
          return

      tests_names = [os.path.splitext(os.path.basename(f))[0] for f in tests_scripts]
      tests_names.sort()

      options: List[ButtonNode] = [
        ButtonNode(text = self._all_tests, data = f"/{TelebotMenuItem.test.command} {self._all_tests}"),
      ]

      options.extend([ButtonNode(text = s, data = f"/{TelebotMenuItem.test.command} {s}") for s in tests_names])

      button = await self._advanced_choice.ask_advanced_choice(
        chat_id = message.chat.id,
        text = self._intro_text,
        options = options,
        max_per_row = 1,
        edit_message_with_user_selection = True,
      )

      await self._execute_tests_workflow(
        chat_id = message.chat.id,
        test_name = button.text,
        tests_scripts = tests_scripts,
      )

    finally:
      await self.release_lock(message.chat.id)

  async def process_test_next_step(
    self,
    chat_id: int,
    test_name: str,
    tests_scripts: List[str],
  ) -> None:
    if not await self.acquire_lock(chat_id):
      return

    try:
      await self._execute_tests_workflow(chat_id, test_name, tests_scripts)
    finally:
      await self.release_lock(chat_id)
      self.remove_logs(tests_scripts)

  async def _execute_tests_workflow(
    self,
    chat_id: int,
    test_name: str,
    tests_scripts: List[str],
  ) -> None:
    if not test_name:
      await self.bot.send_message(chat_id, "Test name is empty")
      return

    if test_name != self._all_tests:
      found = False
      for tests_script in tests_scripts:
        if test_name in tests_script:
          test_name = tests_script
          found = True
          break

      if not found:
        await self.bot.send_message(chat_id, f"Test '{test_name}' not found")
        return

    all_start_time = datetime.now()

    try:
      tests = tests_scripts if test_name == self._all_tests else [test_name]

      failed_count = await self.run_tests(chat_id, tests)
      t = DeyeUtils.format_timedelta(datetime.now() - all_start_time, add_seconds = True)

      await asyncio.sleep(1)

      if failed_count == len(tests):
        await self.send_results(
          tests_scripts,
          chat_id,
          f"{CommonUtils.large_red_circle_emoji} "
          f"<b>All tests failed</b> after {t}. "
          "Check logs for details.",
        )
      elif failed_count > 0:
        await self.send_results(
          tests_scripts,
          chat_id,
          f"{CommonUtils.large_yellow_circle_emoji} "
          f"<b>{failed_count} test(s) failed</b> and "
          f"{len(tests_scripts) - failed_count} test(s) completed successfully in {t}. "
          "Check logs for details.",
        )
      else:
        await self.send_results(
          tests_scripts,
          chat_id,
          f"{CommonUtils.large_green_circle_emoji} "
          f"All tests completed successfully in {t}.",
        )
    except Exception as e:
      t = DeyeUtils.format_timedelta(datetime.now() - all_start_time, add_seconds = True)
      await asyncio.sleep(1)
      await self.bot.send_message(
        chat_id,
        f"{CommonUtils.large_red_circle_emoji} "
        f"Tests failed after {t}. "
        f"Check log files for details: {e}",
      )
    finally:
      self.remove_logs(tests_scripts)

  def remove_logs(self, scripts: List[str]) -> None:
    for script in scripts:
      log_file = os.path.join(self._logs_path, os.path.basename(script).replace(".py", ".log"))
      try:
        os.remove(log_file)
      except Exception:
        pass

  async def run_tests(
    self,
    chat_id: int,
    scripts: List[str],
  ) -> int:
    failed_count = 0
    last_iteration_time = time.time()
    for i, script in enumerate(scripts):
      log_file = os.path.join(self._logs_path, os.path.basename(script).replace(".py", ".log"))
      test_name = os.path.basename(script).replace(".py", "").replace("_", " ")

      # Initialize log file with running header
      with open(log_file, "w", encoding = "utf-8") as f:
        self.write_and_flush(f, f"--- RUNNING [{i + 1}/{len(scripts)}] {test_name} ---\n\n")

      await asyncio.sleep(1)
      self._running_test = (f"{CommonUtils.white_circle_emoji} "
                            f"[{i + 1}/{len(scripts)}] Running: {test_name}")
      await self._progress_message.show(
        chat_id,
        self._running_test,
      )

      await asyncio.sleep(1)
      start_time = datetime.now()

      try:
        # Redirect stdout and stderr directly via shell to avoid file object buffer deadlocks
        cmd = f'"{sys.executable}" -u "{script}" >> "{log_file}" 2>&1'
        process = await asyncio.create_subprocess_shell(cmd)
        await process.wait()
        returncode = process.returncode
      except Exception as e:
        await self._progress_message.hide(chat_id)
        await asyncio.sleep(1)
        with open(log_file, "a", encoding = "utf-8") as f:
          self.write_and_flush(f, f"An exception while running {test_name}: {e}\n")

        t = DeyeUtils.format_timedelta(datetime.now() - start_time, add_seconds = True)
        await self.bot.send_message(
          chat_id,
          f"{CommonUtils.large_red_circle_emoji} "
          f"[{i + 1}/{len(scripts)}] "
          f"<b>Failed</b> after {t}: {test_name}",
          parse_mode = "HTML",
        )
        failed_count += 1
        continue

      if returncode != 0:
        await self._progress_message.hide(chat_id)
        await asyncio.sleep(1)
        msg = f"Error: {test_name} exited with code {returncode}. Tests failed."
        with open(log_file, "a", encoding = "utf-8") as f:
          self.write_and_flush(f, f"{msg}\n")

        t = DeyeUtils.format_timedelta(datetime.now() - start_time, add_seconds = True)
        await self.bot.send_message(
          chat_id,
          f"{CommonUtils.large_red_circle_emoji} "
          f"[{i + 1}/{len(scripts)}] "
          f"<b>Failed</b> after {t}: {test_name}",
          parse_mode = "HTML",
        )
        failed_count += 1
        continue

      t = DeyeUtils.format_timedelta(datetime.now() - start_time, add_seconds = True)

      # Ensure at least X seconds since the previous iteration
      elapsed = time.time() - last_iteration_time
      if elapsed < 5:
        await asyncio.sleep(5 - elapsed)

      await self._progress_message.hide(chat_id)
      await asyncio.sleep(1)

      last_iteration_time = time.time()
      await self.bot.send_message(
        chat_id,
        f"{CommonUtils.large_green_circle_emoji} "
        f"[{i + 1}/{len(scripts)}] "
        f"<b>Success</b> after {t}: {test_name}",
        parse_mode = "HTML",
      )

    await asyncio.sleep(1)
    return failed_count

  def write_and_flush(self, f: TextIO, text: str) -> None:
    """Write text to file, flush Python and OS buffers."""
    f.write(text)
    f.flush()
    try:
      os.fsync(f.fileno())
    except Exception:
      pass

  async def send_results(self, scripts: List[str], chat_id: int, message: str) -> None:
    """
    Collects all available log files related to the provided scripts,
    combines them into a single ZIP archive, sends it to the specified Telegram chat,
    and then removes both the original log files and the created ZIP file.

    Parameters:
      scripts: List[str]
          A list of script file paths (.py) whose corresponding log files should be sent.
      chat_id: int
          The Telegram chat ID where the files will be sent.
      message: str
          The message text that will accompany the sent ZIP file.

    Returns:
      None: The method performs its actions (sending files and cleanup) and does not
    """
    all_log_files: List[str] = []

    # Collect log files from scripts
    for script in scripts:
      file_path = os.path.join(self._logs_path, os.path.basename(script).replace(".py", ".log"))
      if os.path.exists(file_path):
        all_log_files.append(file_path)

    if not all_log_files:
      await self.bot.send_message(chat_id, message, parse_mode = "HTML")
      return

    # Create one combined zip
    zip_file_name = self.create_combined_zip(all_log_files)

    try:
      with open(zip_file_name, "rb") as f:
        await self.bot.send_document(
          chat_id,
          telebot.types.InputFile(f, file_name = os.path.basename(zip_file_name)),
          caption = message + " Log files attached.",
          parse_mode = "HTML",
        )
    finally:
      try:
        os.remove(zip_file_name)
      except Exception:
        pass

      self.remove_logs(scripts)

  def create_combined_zip(self, files: List[str]) -> str:
    """
    Creates a single ZIP archive containing all specified log files.

    Each file is added to the archive under its base name (without directories)
    to keep the ZIP clean and portable. The resulting ZIP filename includes
    a timestamp to ensure uniqueness.

    Parameters:
      files: List[str]
          A list of absolute paths to the log files that should be included in the archive.

    Returns:
      str: The name of the created ZIP file (relative to the current working directory).
    """
    zip_file_name = os.path.join(
      self._logs_path,
      f"test-logs-{datetime.now().strftime('%Y-%m-%d-%H-%M-%S')}.zip",
    )

    with zipfile.ZipFile(zip_file_name, "w", zipfile.ZIP_DEFLATED) as zf:
      for file_path in files:
        zf.write(file_path, arcname = os.path.basename(file_path))

    return zip_file_name

  async def acquire_lock(self, chat_id: int) -> bool:
    try:
      self._locker.acquire(timeout = 0)
      return True
    except (DeyeLockAlreadyAcquiredException, DeyeLockTimeoutException):
      await self._progress_message.hide(chat_id)
      await self._progress_message.show(chat_id, self._running_test)
      return False
    except Exception as e:
      await self._progress_message.hide(chat_id)
      await self.bot.send_message(
        chat_id,
        str(e),
      )
      return False

  async def release_lock(self, chat_id: int) -> None:
    try:
      self._locker.release()
      await self._progress_message.hide(chat_id)
    except Exception:
      pass

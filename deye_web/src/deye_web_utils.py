import gc
import logging
import os
import re
import signal
import tempfile
import threading
import asyncio
import zlib
import random
import inspect
import secrets

from typing import Any, Dict, List
from collections import Counter

from common.locker.deye_file_lock import DeyeFileLock
from common.locker.deye_file_with_lock_async import DeyeFileWithLockAsync
from deye_web.src.back.deye_web_remote_command import DeyeWebRemoteCommand
from deye_web.src.deye_web_constants import DeyeWebConstants

class DeyeWebUtils:
  _id_stack: List[int] = []
  _lock = threading.Lock()

  APP_ID_FILE_NAME = "deyeweb_appid.txt"
  SPACES_REGEXP = re.compile(r"\s{2,}")

  @staticmethod
  def _generate_id() -> int:
    """Generate a unique 7-digit integer."""
    return random.randint(1_000_000, 9_999_999)

  @staticmethod
  def get_comment(obj: Any, method: str, text: str) -> str:
    if not DeyeWebConstants.add_html_comments:
      return ""

    class_name = f"{obj.__class__.__name__}" if obj is not None else "Unknown"
    return f"<!-- {text} {class_name}: {method} -->"

  @staticmethod
  def begin_comment(obj: Any) -> str:
    if not DeyeWebConstants.add_html_comments:
      return ""

    # Should be called from here and can't be nested!
    method = "Unknown"
    frame = inspect.currentframe()
    if frame is not None and frame.f_back is not None:
      method = frame.f_back.f_code.co_name

    id = DeyeWebUtils._generate_id()

    with DeyeWebUtils._lock:
      DeyeWebUtils._id_stack.append(id)

    return DeyeWebUtils.get_comment(obj, method, f"{id} BEGIN")

  @staticmethod
  def end_comment(obj: Any) -> str:
    if not DeyeWebConstants.add_html_comments:
      return ""

    # Should be called from here and can't be nested!
    method = "Unknown"
    frame = inspect.currentframe()
    if frame is not None and frame.f_back is not None:
      method = frame.f_back.f_code.co_name

    with DeyeWebUtils._lock:
      if not DeyeWebUtils._id_stack:
        raise RuntimeError("No matching BEGIN for END")

      id = DeyeWebUtils._id_stack.pop()

    return DeyeWebUtils.get_comment(obj, method, f"{id} END")

  @staticmethod
  def short(string: str) -> str:
    str = string.lower()
    if DeyeWebConstants.user_short_html_ids:
      return DeyeWebUtils.get_shortened_string(str)
    return str

  @staticmethod
  def clean(string: str) -> str:
    if DeyeWebConstants.clean_html_code:
      string = DeyeWebUtils.SPACES_REGEXP.sub(" ", string)
      string = string.replace("> ", ">")
      string = string.replace(" <", "<")
    elif DeyeWebConstants.add_html_comments:
      string = string.replace("--><!--", "-->\n<!--")
    return string.strip()

  @staticmethod
  def get_shortened_string(string: str) -> str:
    """
    Generate a shortened unique string for a given name using crc32.

    Args:
        name (str): The original string (e.g., register name).

    Returns:
        str: Shortened unique string in hexadecimal.

    Example:
        >>> get_shortened_string("master_battery_soc")
        '1a2b3c4d'
    """
    # Compute CRC32
    crc = zlib.crc32(string.encode("utf-8"))
    # Convert to hex, remove '0x' and pad zeros
    return f"{crc:08x}"

  @staticmethod
  def get_json_field(json_data: Dict[str, Any], field_name: str) -> str:
    if field_name not in json_data:
      raise ValueError(f"Missing '{field_name}' field in JSON")

    value = json_data[field_name]

    if not isinstance(value, str):
      raise TypeError(f"Field '{field_name}' must be a string")

    return value

  @staticmethod
  def get_session_id(json_data: Dict[str, Any]) -> str:
    session_id = DeyeWebUtils.get_json_field(json_data, DeyeWebConstants.json_session_id_field)
    session_id = re.sub(r"[^a-zA-Z0-9-]+", "-", session_id).strip("-")

    if not session_id:
      raise ValueError(f"Field '{DeyeWebConstants.json_session_id_field}' is empty")

    return session_id

  @staticmethod
  def get_deye_class_objects_count() -> str:
    # Get all live objects
    all_objects = gc.get_objects()

    # Count objects of classes containing "deye" (case-insensitive)
    deye_counter = Counter(type(obj).__name__ for obj in all_objects if "deye" in type(obj).__name__.lower())

    # Sort classes by descending count
    sorted_deye = sorted(deye_counter.items(), key = lambda x: x[1], reverse = True)

    # Form string to write to file (each class name and count on a new line)
    output_lines = [f"{cls_name}: {count}" for cls_name, count in sorted_deye]
    return "\n".join(output_lines)

  @staticmethod
  def get_tail(string: str, separator: str) -> str:
    """
    Return the substring after the last occurrence of a given separator.

    Args:
        string (str): The input string.
        separator (str): The separator to search for.

    Returns:
        str: The substring from the character after the last occurrence
              of the separator to the end of the string. If the separator
              is not found, the entire original string is returned.
    """
    # Find the position of the last occurrence of the separator
    pos = string.rfind(separator)

    # If separator is not found, return the whole string
    if pos == -1:
      return string

    # Return the substring after the last separator
    return string[pos + 1:]

  @staticmethod
  def file_truncate(filename: str) -> None:
    """
    Safely clears the contents of a file using an exclusive system lock.

    This method opens the file in 'a+' mode to ensure it exists, acquires
    an exclusive lock to prevent race conditions during concurrent access,
    and then truncates the file size to zero.

    Args:
        filename (str): The absolute or relative path to the file to be truncated.

    Raises:
        OSError: If the file cannot be opened or locking fails.
    """
    # Open in "a+" to handle existence and locking in one go
    with open(filename, "a+", encoding = "utf-8") as f:
      try:
        DeyeFileLock.flock(f, DeyeFileLock.LOCK_EX)

        # Truncate content
        f.seek(0)
        f.truncate(0)
        f.flush()
      finally:
        DeyeFileLock.flock(f, DeyeFileLock.LOCK_UN)

  @staticmethod
  def get_remote_command(command: DeyeWebRemoteCommand, id: str) -> str:
    """
    Generate a JavaScript function call string to send a remote command.

    Args:
      command (DeyeWebRemoteCommand): The remote command to send.
      id (str): The identifier of the target html field.

    Returns:
      str: A formatted JavaScript string that calls sendCommand with the command name and id.
         Format: "sendCommand('<command_name>', '<id>');"
    """
    return f"sendCommand('{command.name}', '{id}');"

  @staticmethod
  async def get_app_id(logger: logging.Logger) -> str:
    # Persist the app ID in a file because we also support a
    # serverless mode where it needs to be preserved across requests
    fname = os.path.join(tempfile.gettempdir(), DeyeWebUtils.APP_ID_FILE_NAME)
    async with DeyeFileWithLockAsync(fname, "a+") as f:
      f.seek(0)
      app_id = str(f.read()).strip()
      if app_id:
        logger.info(f"Got existing App ID: {app_id}")
        return app_id

      app_id = secrets.token_hex(8)

      f.seek(0)
      f.truncate(0)
      f.write(app_id)
      f.flush()

    logger.info(f"Generate new unique App ID: {app_id}")
    return app_id

  @staticmethod
  async def shutdown_with_delay(delay: int = 1) -> None:
    """
    Schedules a process termination after a specified delay.

    This method creates a background task that waits for 'delay'
    seconds and then sends a SIGTERM signal to the current process.
    It is typically used to allow a server to send a final confirmation
    response to a client before shutting down.

    Args:
        delay (int): Time in seconds to wait before termination.
    """
    async def delayed_kill() -> None:
      await asyncio.sleep(delay)
      signal.raise_signal(signal.SIGTERM)
      await asyncio.sleep(15)
      # Exit will never fire if server has stopped in right way
      os._exit(1)

    asyncio.create_task(delayed_kill())

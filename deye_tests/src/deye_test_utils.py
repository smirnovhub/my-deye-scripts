import asyncio
import io
import json
import logging
import os
import shutil
import socket
import subprocess
import sys
import time
import uvicorn
import logging.config
import multiprocessing
import unittest

from pathlib import Path
from typing import AsyncGenerator, AsyncIterator, List, Tuple, Any, Type
from contextlib import asynccontextmanager, contextmanager, redirect_stdout

from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye.src.loggers.deye_logger import DeyeLogger
from common.utils.env_utils import EnvUtils

class DeyeTestUtils:
  storage_server_host = '127.0.0.1'
  storage_server_port = 5000

  @staticmethod
  def setup_test_environment(log_name: str) -> None:
    os.environ[EnvUtils.IS_TEST_RUN] = 'true'
    os.environ[EnvUtils.DEYE_LOG_NAME] = log_name

    num = 1
    port = 7000

    os.environ[EnvUtils.DEYE_MASTER_LOGGER_HOST] = '127.0.0.1'
    os.environ[EnvUtils.DEYE_MASTER_LOGGER_SERIAL] = str(num)
    os.environ[EnvUtils.DEYE_MASTER_LOGGER_PORT] = str(port)

    for i in range(1, 4):
      num += 1
      port += 1
      os.environ[EnvUtils.DEYE_SLAVE_LOGGER_HOST.format(i)] = '127.0.0.1'
      os.environ[EnvUtils.DEYE_SLAVE_LOGGER_SERIAL.format(i)] = str(num)
      os.environ[EnvUtils.DEYE_SLAVE_LOGGER_PORT.format(i)] = str(port)

    os.environ[EnvUtils.REMOTE_CACHE_SERVER_URL] = ""
    os.environ[EnvUtils.STOP_SIGNAL] = "SIGUSR1"

  @staticmethod
  def turn_on_remote_cache() -> None:
    os.environ[EnvUtils.REMOTE_CACHE_SERVER_URL] = (f"http://{DeyeTestUtils.storage_server_host}:"
                                                    f"{DeyeTestUtils.storage_server_port}/cache")

  @staticmethod
  @contextmanager
  def storage_server(log: logging.Logger):
    # Start the server process
    DeyeTestUtils.log_github_group_start("Initialize")
    try:
      server_process = DeyeTestUtils._run_storage_server()
    finally:
      DeyeTestUtils.log_github_group_end(log)

    try:
      yield
    finally:
      # Stop the server process automatically when exiting the 'with' block
      DeyeTestUtils.log_github_group_start("Shutdown")
      try:
        DeyeTestUtils._stop_storage_server(server_process)
      finally:
        DeyeTestUtils.log_github_group_end(log)

  @staticmethod
  def _run_storage_server() -> multiprocessing.Process:
    logger = logging.getLogger()
    logger.info(f"Starting storage server at {DeyeTestUtils.storage_server_host}:"
                f"{DeyeTestUtils.storage_server_port}...")
    server_process = multiprocessing.Process(target = DeyeTestUtils._run_server, daemon = True)
    server_process.start()

    # Waiting for server start
    DeyeTestUtils._wait_for_storage_server_ready()

    # Check if server is alive
    if not server_process.is_alive():
      exit_code = server_process.exitcode
      logger.error(f"Storage server died with exit code {exit_code}")
      sys.exit(1)

    return server_process

  @staticmethod
  def _stop_storage_server(process: multiprocessing.Process) -> None:
    logger = logging.getLogger()
    logger.info("Shutting storage server down...")
    process.terminate()
    process.join()
    logger.info("Storage server stopped.")

  @staticmethod
  def _run_server() -> None:
    # Load the config from the JSON file
    current_dir = Path(__file__).parent.resolve()
    config_path = current_dir / "log_config.json"

    if not config_path.exists():
      print(f"Config not found at: {config_path}")
      sys.exit(1)

    try:
      with open(config_path, "r") as f:
        log_config = json.load(f)
      logging.config.dictConfig(log_config)
      logger = logging.getLogger(__name__)
    except Exception as e:
      print(f"Failed to load logging config: {e}")
      sys.exit(1)

    try:
      for logger_name in ["uvicorn", "uvicorn.default", "uvicorn.error", "uvicorn.access"]:
        log = logging.getLogger(logger_name)
        log.propagate = False

      from deye_storage.deye_storage_server import app

      uvicorn.run(
        app,
        host = DeyeTestUtils.storage_server_host,
        port = DeyeTestUtils.storage_server_port,
        log_config = log_config,
        proxy_headers = False,
        forwarded_allow_ips = None,
        use_colors = False,
      )
    except Exception as e:
      logger.error(f"Failed to run storage server: {e}", exc_info = e)
      sys.exit(1)

  @staticmethod
  def _wait_for_storage_server_ready(timeout: float = 5) -> bool:
    """
    Wait until the server port is open.
    """
    logger = logging.getLogger()
    logger.info("Waiting for storage server to be ready...")

    start_time = time.time()
    while time.time() - start_time < timeout:
      try:
        with socket.create_connection(
          (
            DeyeTestUtils.storage_server_host,
            DeyeTestUtils.storage_server_port,
          ),
            timeout = 0.1,
        ):
          logger.info("Storage server is ready!")
          return True
      except (ConnectionRefusedError, OSError):
        time.sleep(0.1)

    logger.error("Storage server did not become ready in time.")
    return False

  @staticmethod
  @asynccontextmanager
  async def solarman_server(logger: DeyeLogger) -> AsyncIterator[SolarmanTestServer]:
    server = await DeyeTestUtils.start_solarman_server(logger)
    try:
      yield server
    finally:
      await server.stop_server_async()

  @staticmethod
  @asynccontextmanager
  async def solarman_servers(loggers: List[DeyeLogger]) -> AsyncIterator[List[SolarmanTestServer]]:
    servers = await DeyeTestUtils.start_solarman_servers(loggers)
    try:
      yield servers
    finally:
      stop_tasks = [server.stop_server_async() for server in servers]
      if stop_tasks:
        await asyncio.gather(*stop_tasks, return_exceptions = True)

  @staticmethod
  @asynccontextmanager
  async def collect_output() -> AsyncGenerator[io.StringIO, None]:
    output_buffer = io.StringIO()

    # We wrap redirect_stdout inside the try block
    with redirect_stdout(output_buffer):
      # Yield the buffer so the caller can read from it if needed
      yield output_buffer

  @staticmethod
  async def start_solarman_server(logger: DeyeLogger) -> SolarmanTestServer:
    server = SolarmanTestServer(
      name = logger.name,
      address = logger.address,
      serial = logger.serial,
      port = logger.port,
    )

    if not await DeyeTestHelper.wait_for_solarman_servers_ready([logger]):
      raise RuntimeError("Can't start solarman test server")

    return server

  @staticmethod
  async def start_solarman_servers(loggers: List[DeyeLogger]) -> List[SolarmanTestServer]:
    servers: List[SolarmanTestServer] = []

    for logger in loggers:
      server = SolarmanTestServer(
        name = logger.name,
        address = logger.address,
        serial = logger.serial,
        port = logger.port,
      )

      servers.append(server)

    if not await DeyeTestHelper.wait_for_solarman_servers_ready(loggers):
      raise RuntimeError("Can't start solarman test servers")

    return servers

  @staticmethod
  def setup_logging() -> logging.Logger:
    logging.basicConfig(
      level = logging.INFO,
      format = "[%(asctime)s.%(msecs)03d] [%(levelname)s] %(message)s",
      datefmt = "%Y-%m-%d %H:%M:%S",
      stream = sys.stdout,
    )

    return logging.getLogger()

  @staticmethod
  def log_github_group_start(title: str) -> None:
    if os.environ.get("GITHUB_ACTIONS") == "true":
      print(f"::group::{title}", flush = True)

  @staticmethod
  def log_github_group_end(log: logging.Logger) -> None:
    if os.environ.get("GITHUB_ACTIONS") == "true":
      # Flush handlers before closing the group so log lines stay inside it
      for handler in log.handlers:
        if hasattr(handler, "flush"):
          handler.flush()

      print("::endgroup::", flush = True)

  @staticmethod
  def get_code_check_dirs(
    root: Path,
    exclude_dirs: List[str],
    log: logging.Logger,
    test_name: str,
  ) -> List[str]:
    dirs: List[str] = []
    resolved_root = root.resolve()

    def log_skip(entry_name: str, reason: str) -> None:
      DeyeTestUtils.log_github_group_start(f"{test_name} {entry_name}")
      try:
        log.info(f"Skipping {entry_name}: {reason}")
      finally:
        DeyeTestUtils.log_github_group_end(log)

    for entry in sorted(resolved_root.iterdir(), key = lambda p: p.name):
      if not entry.is_dir():
        continue

      if entry.name.startswith("."):
        continue

      if entry.name in exclude_dirs:
        log_skip(entry.name, "folder excluded")
        continue

      if not any(entry.rglob("*.py")):
        log_skip(entry.name, "no python files found")
        continue

      # Keep paths relative to repository root so subprocess cwd stays deterministic
      dirs.append(entry.relative_to(resolved_root).as_posix())

    return dirs

  @staticmethod
  def run_dir_checks(
    repo_root: Path,
    exclude_dirs: List[str],
    test_name: str,
    base_cmd: List[str],
  ) -> int:
    if not base_cmd:
      raise ValueError("base_cmd must not be empty")

    logger = DeyeTestUtils.setup_logging()
    resolved_root = repo_root.resolve()

    cache_dir = resolved_root / ".mypy_cache"
    if cache_dir.is_dir():
      # Remove stale mypy cache in the repository root
      logger.info("Removing mypy cache...")
      shutil.rmtree(cache_dir)

    dirs = DeyeTestUtils.get_code_check_dirs(
      resolved_root,
      exclude_dirs,
      logger,
      test_name,
    )

    failed_dirs: List[Tuple[str, int]] = []

    for dir_name in dirs:
      target = resolved_root / dir_name
      if not target.is_dir():
        logger.error(f"Directory does not exist: {target}")
        raise FileNotFoundError(f"Directory does not exist: '{target}'")

      DeyeTestUtils.log_github_group_start(f"{test_name} {dir_name}")
      try:
        commands = [*base_cmd, dir_name]

        logger.info(f"Running {test_name} for {dir_name}...")
        logger.info(f"Command to execute: {commands}")

        result = subprocess.run(
          commands,
          cwd = resolved_root,
          capture_output = True,
          text = True,
          encoding = "utf-8",
          errors = "replace",
        )

        stdout = (result.stdout or "").strip()
        stderr = (result.stderr or "").strip()
        output = f"{stdout}\n{stderr}".strip()

        logger.info("Command output:")
        for line in output.splitlines():
          logger.info(line)

        if result.returncode != 0:
          logger.error(f"Command returned non-zero exit code: {result.returncode} for {dir_name}.")
          failed_dirs.append((dir_name, result.returncode))
      finally:
        DeyeTestUtils.log_github_group_end(logger)

    DeyeTestUtils.log_github_group_start(f"{test_name} summary")

    try:
      if failed_dirs:
        summary = ", ".join(f"{name} (code {code})" for name, code in failed_dirs)
        logger.error(f"{test_name} failed for directories: {summary}")
      else:
        logger.info(f"{test_name} passed for all {len(dirs)} directories.")
    finally:
      DeyeTestUtils.log_github_group_end(logger)

    return 1 if failed_dirs else 0

  @staticmethod
  def create_github_group_test_result(log: logging.Logger) -> Type[unittest.TextTestResult[Any]]:
    """Create a TextTestResult subclass that wraps each test in GitHub Actions groups."""
    class GitHubGroupTestResult(unittest.TextTestResult):
      def __init__(
        self,
        stream: Any,
        descriptions: bool,
        verbosity: int,
      ) -> None:
        # Accept any stream wrapper to satisfy typeshed _WritelnDecorator compatibility
        super().__init__(stream, descriptions, verbosity)

      def _get_test_name(self, test: unittest.TestCase) -> str:
        method_name = getattr(test, "_testMethodName", None)
        if isinstance(method_name, str) and method_name:
          return method_name

        # Fallback for custom test wrappers where _testMethodName is absent
        return str(test).split(" ", 1)[0]

      def startTest(self, test: unittest.TestCase) -> None:
        DeyeTestUtils.log_github_group_start(self._get_test_name(test))
        super().startTest(test)

      def stopTest(self, test: unittest.TestCase) -> None:
        # Flush stream before closing the group so unittest output stays inside
        self.stream.flush()
        super().stopTest(test)
        DeyeTestUtils.log_github_group_end(log)

    return GitHubGroupTestResult

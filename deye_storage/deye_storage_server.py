import os
import sys
import signal
import asyncio
import logging
import uvicorn

from pathlib import Path
from datetime import timedelta
from typing import Dict, Any, Optional
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from fastapi.responses import JSONResponse
from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.gzip import GZipMiddleware

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent))

from common.utils.common_utils import CommonUtils
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync
from common.utils.log_utils import LogUtils
from deye_storage.src.deye_storage_config import DeyeStorageConfig
from deye_storage.src.deye_storage_manager import DeyeStorageManager

config = DeyeStorageConfig()

DATA_DIR = f"data/{config.LOG_NAME}"

try:
  # Ensure data dir exists
  os.makedirs(DATA_DIR, exist_ok = True)
except Exception:
  logging.exception(f"Failed to create data directory '{DATA_DIR}'")
  raise

# Path for the persistent storage file
STORAGE_SAVE_FILE_PATH = os.path.join(DATA_DIR, "storage_save.json")
STORAGE_FILE_PATH = os.path.join(DATA_DIR, "storage.json")
CACHE_FILE_PATH = os.path.join(DATA_DIR, "cache.json")
AVERAGE_FILE_PATH = os.path.join(DATA_DIR, "average.json")
STOP_SIGNAL = config.STOP_SIGNAL

logger = LogUtils.setup_hourly_overwrite_file_logger(
  log_dir = DATA_DIR,
  log_file_template = "deye-storage-{0}.log",
)

cache_manager = DeyeStorageManager(
  config = config,
  logger = logger,
)

average_manager = DeyeStorageManager(
  config = config,
  logger = logger,
)

storage_manager = DeyeStorageManager(
  config = config,
  logger = logger,
)

async def save_storage_with_interval(interval: timedelta) -> None:
  while True:
    await asyncio.sleep(interval.total_seconds())
    storage_manager.save_to_file(STORAGE_FILE_PATH)

def resolve_signal(signal_name: str) -> Optional[signal.Signals]:
  raw_signal = getattr(signal, signal_name, None)
  if isinstance(raw_signal, signal.Signals):
    return raw_signal
  return None

async def delayed_sigterm(delay: timedelta) -> None:
  # Keep serving incoming requests while waiting before triggering standard shutdown
  await asyncio.sleep(delay.total_seconds())
  logger.info(f"Grace delay of {delay.total_seconds():.0f}s elapsed, sending SIGTERM...")
  signal.raise_signal(signal.SIGTERM)

# Define the lifespan context manager
@asynccontextmanager
async def lifespan_handler(app: FastAPI) -> AsyncGenerator[None, None]:
  """
  Manage the lifespan of the FastAPI application.

  This function handles startup and shutdown events for the Deye Storage service.
  """
  # This code runs on startup
  logger.info("----- Deye Storage started -----")
  config.print_config(logger)
  logger.info("------------------------------")

  external_ip = CommonUtils.get_external_ip()
  actual_ip = external_ip if external_ip else config.SERVER_HOST

  logger.info(f"Listening on: {actual_ip}:{config.SERVER_PORT}")

  # Storage restoring logic
  storage_manager.load_from_file(STORAGE_SAVE_FILE_PATH)

  # Launch the periodic storage saving
  save_task = asyncio.create_task(save_storage_with_interval(config.STORAGE_SAVE_INTERVAL))

  loop = asyncio.get_running_loop()
  stop_signal = resolve_signal(STOP_SIGNAL)

  # Intercept the configured stop signal (such as SIGUSR1 via `stop_signal: SIGUSR1` in Docker Compose instead of
  # SIGTERM) so shutdown is delayed rather than immediate, allowing dependent services to finish writing their final
  # state to storage while this server stays up. In Compose, `stop_grace_period: 30s` sets the total window before
  # Docker sends SIGKILL, which must comfortably cover this grace delay, final client requests, and state persistence
  # on shutdown. Once triggered, the handler detaches itself to prevent duplicate tasks, snapshots current storage
  # immediately, schedules a background sleep to keep serving requests during the grace window, and then sends
  # SIGTERM so Uvicorn performs its normal shutdown and final persistence pass.
  def on_stop_signal() -> None:
    logger.warning(f"{STOP_SIGNAL} received, delaying shutdown for {config.SHUTDOWN_DELAY.total_seconds():.0f}s...")

    # Unregister handler so repeated STOP_SIGNAL signals do not schedule extra tasks
    if stop_signal is not None:
      loop.remove_signal_handler(stop_signal)

    storage_manager.save_to_file(STORAGE_SAVE_FILE_PATH)
    asyncio.create_task(delayed_sigterm(config.SHUTDOWN_DELAY))

  if stop_signal is not None:
    try:
      loop.add_signal_handler(stop_signal, on_stop_signal)
    except (NotImplementedError, RuntimeError):
      logger.warning(f"Platform doesn't support {STOP_SIGNAL}, delayed stop via signal is disabled")
      stop_signal = None
  else:
    logger.warning(f"Platform doesn't support {STOP_SIGNAL}, delayed stop via signal is disabled")

  # The application runs here
  try:
    yield
  finally:
    if stop_signal is not None:
      loop.remove_signal_handler(stop_signal)

    # This code runs on shutdown
    logger.info("Deye Storage service is shutting down...")

    # Storage save logic
    storage_manager.save_to_file(STORAGE_SAVE_FILE_PATH)
    cache_manager.save_to_file(CACHE_FILE_PATH)
    average_manager.save_to_file(AVERAGE_FILE_PATH)

    # Stop periodic save task and wait for its cleanup
    save_task.cancel()
    await asyncio.gather(save_task, return_exceptions = True)

    for handler in logging.getLogger().handlers:
      handler.flush()

    sys.stdout.flush()
    sys.stderr.flush()

app = FastAPI(
  lifespan = lifespan_handler,
  docs_url = "/",
  # This setting hides the "Schemas" section at the bottom
  swagger_ui_parameters = {"defaultModelsExpandDepth": -1},
)

app.add_middleware(GZipMiddleware, minimum_size = 1024)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> Response:
  # Log the path and stack trace once for the entire application
  original_exc = CommonUtils.get_original_error(exc)
  # Extract clean message
  error_message = str(original_exc)

  if isinstance(original_exc, KeyError):
    error_message = f"KeyError: {error_message}"

  logger.error(f"Exception at {request.url.path}: {error_message}", exc_info = exc)

  return JSONResponse(
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR,
    content = {
      "detail": f"deyestorage: {error_message}",
      "path": request.url.path,
    },
  )

@app.get("/ping", tags = ["Server Health Operations"])
def ping() -> Dict[str, Any]:
  """
  Health check endpoint that verifies the service is running
  """
  return {"status": "success"}

# ===================================
# = CACHE LOGIC (TEMPORARY STORAGE) =
# ===================================

@app.get("/cache/{key}", tags = ["Cache Read Operations"])
async def get_cache_by_key(key: str) -> Dict[str, Any]:
  """
  Returns cached data for the specified key
  """
  return cache_manager.get(key)

@app.post("/cache/{key}", tags = ["Cache Update Operations"])
async def update_cache_by_key(key: str, json_data: Dict[str, Any], request: Request) -> Dict[str, Any]:
  """
  Updates the storage data for the specified key using a recursive deep merge.
  Works with any nested JSON structure
  """
  request_body = await request.body()
  return cache_manager.update(
    key = key,
    json_data = json_data,
    request_headers = request.headers,
    request_body = request_body,
    request_client = request.client,
  )

@app.delete("/cache/{key}", tags = ["Cache Remove Operations"])
async def remove_cache_by_key(key: str) -> Dict[str, Any]:
  """
  Remove the cache data for the specific key
  """
  return cache_manager.remove(key = key)

@app.delete("/cache", tags = ["Cache Remove Operations"])
async def remove_all_cache() -> Dict[str, Any]:
  """
  Remove all cached data for all keys
  """
  return cache_manager.clear()

@app.options("/cache", tags = ["Cache Statistics Operations"])
async def get_cache_stat() -> Dict[str, Any]:
  return cache_manager.get_stat()

# =====================================
# = STORAGE LOGIC (PERMANENT STORAGE) =
# =====================================

@app.get("/storage/{key}", tags = ["Storage Read Operations"])
async def get_storage_by_key(key: str) -> Dict[str, Any]:
  """
  Returns stored data for the specified key
  """
  return storage_manager.get(key)

@app.post("/storage/{key}", tags = ["Storage Update Operations"])
async def update_storage_by_key(key: str, json_data: Dict[str, Any], request: Request) -> Dict[str, Any]:
  """
  Updates the storage data for the specified key using a recursive deep merge.
  Works with any nested JSON structure
  """
  request_body = await request.body()
  return storage_manager.update(
    key = key,
    json_data = json_data,
    request_headers = request.headers,
    request_body = request_body,
    request_client = request.client,
  )

@app.delete("/storage/{key}", tags = ["Storage Remove Operations"])
async def remove_storage_by_key(key: str) -> Dict[str, Any]:
  """
  Remove the storage data for the specific key
  """
  return storage_manager.remove(key = key)

@app.options("/storage", tags = ["Storage Statistics Operations"])
async def get_storage_stat() -> Dict[str, Any]:
  return storage_manager.get_stat()

# =====================================
# = AVERAGE LOGIC (TEMPORARY STORAGE) =
# =====================================

@app.get("/average/{key}", tags = ["Average Operations"])
async def get_average(key: str) -> Dict[str, Any]:
  """
  Get the current calculated average and both totals for the specified key.
  """
  return average_manager.get_average(key)

@app.delete("/average/{key}", tags = ["Average Operations"])
async def remove_average(key: str) -> Dict[str, Any]:
  """
  Remove the calculated average for the specified key.
  """
  return average_manager.remove(key = key)

@app.post("/average/{key}/{count1}/{count2}", tags = ["Average Operations"])
async def update_average(key: str, count1: float, count2: float, request: Request) -> Dict[str, Any]:
  """
  Update totals using path parameters: /average/my_key/10.5/20
  Returns the calculated weighted average: count1 / (count1 + count2)
  """
  return average_manager.update_average(
    key = key,
    count1 = count1,
    count2 = count2,
    request_client = request.client,
  )

if __name__ == "__main__":
  config.print_usage(logger)

  uvicorn.run(
    app,
    host = config.SERVER_HOST,
    port = config.SERVER_PORT,
    timeout_keep_alive = HttpSessionSingletonAsync.KEEPALIVE_TIMEOUT,
    proxy_headers = False,
    forwarded_allow_ips = None,
    log_config = None,
    use_colors = False,
  )

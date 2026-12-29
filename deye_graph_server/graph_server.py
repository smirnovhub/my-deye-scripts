import sys
import asyncio
import logging
import uvicorn

from pathlib import Path
from typing import Any, Dict
from datetime import datetime
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from fastapi.responses import JSONResponse
from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.gzip import GZipMiddleware
from starlette.middleware import gzip

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent))

from common.utils.common_utils import CommonUtils
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync
from common.utils.log_utils import LogUtils
from deye_graph_server.src.deye_graph_manager import DeyeGraphManager
from deye_graph_server.src.deye_graph_server_config import DeyeGraphServerConfig

config = DeyeGraphServerConfig()

DATA_DIR = f"data/{config.LOG_NAME}"

logger = LogUtils.setup_hourly_overwrite_file_logger(
  log_dir = DATA_DIR,
  log_file_template = "deye-graph-server-{0}.log",
)

# Define the lifespan context manager
@asynccontextmanager
async def lifespan_handler(app: FastAPI) -> AsyncGenerator[None, None]:
  """
  Manage the lifespan of the FastAPI application.

  This function handles startup and shutdown events for the Deye Storage service.
  """
  # This code runs on startup
  logger.info("----- Deye Graph server started -----")
  config.print_config(logger)
  logger.info("------------------------------")

  external_ip = CommonUtils.get_external_ip()
  actual_ip = external_ip if external_ip else config.SERVER_HOST

  logger.info(f"Listening on: {actual_ip}:{config.SERVER_PORT}")

  # The application runs here
  yield

  # This code runs on shutdown
  logger.info("Deye Graph server is shutting down...")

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
gzip.DEFAULT_EXCLUDED_CONTENT_TYPES = (
  "image/png",
  "application/zip",
) # type: ignore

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
      "detail": f"deye-graph-server: {error_message}",
      "path": request.url.path,
    },
  )

graph_manager = DeyeGraphManager(
  config = config,
  logger = logger,
)

@app.get("/ping", tags = ["Server Health Operations"])
def ping() -> Dict[str, Any]:
  """
  Health check endpoint that verifies the service is running
  """
  return {"status": "success"}

@app.get("/graphs", tags = ["Graphs Operations"])
def get_graphs() -> Dict[str, Any]:
  dates = graph_manager.get_available_dates()
  return {"dates": sorted([d.isoformat() for d in dates], reverse = True)}

@app.get("/graphs/{graph_date}", tags = ["Graphs Operations"])
async def get_graphs_by_date(graph_date: str) -> Dict[str, Any]:
  target_date = datetime.strptime(graph_date, "%Y-%m-%d").date()
  return graph_manager.get_inverters_by_date(target_date).to_dict()

@app.get("/graphs/png/{graph_date}/{inverter}/{graph_name}", tags = ["Graphs Operations"])
async def get_graphs_png(graph_date: str, inverter: str, graph_name: str) -> Response:
  target_date = datetime.strptime(graph_date, "%Y-%m-%d").date()

  loop = asyncio.get_running_loop()

  image_bytes = await loop.run_in_executor(
    None,
    graph_manager.generate_graph_image,
    target_date,
    inverter,
    graph_name,
    "png",
  )

  filename = f"{graph_date}_{inverter}_{graph_name}.png"

  return Response(
    content = image_bytes,
    media_type = "image/png",
    headers = {
      "Content-Disposition": f'inline; filename="{filename}"',
    },
  )

@app.get("/graphs/svg/{graph_date}/{inverter}/{graph_name}", tags = ["Graphs Operations"])
async def get_graphs_svg(graph_date: str, inverter: str, graph_name: str) -> Response:
  target_date = datetime.strptime(graph_date, "%Y-%m-%d").date()

  loop = asyncio.get_running_loop()

  image_bytes = await loop.run_in_executor(
    None,
    graph_manager.generate_graph_image,
    target_date,
    inverter,
    graph_name,
    "svg",
  )

  filename = f"{graph_date}_{inverter}_{graph_name}.svg"

  return Response(
    content = image_bytes,
    media_type = "image/svg+xml",
    headers = {
      "Content-Disposition": f'inline; filename="{filename}"',
    },
  )

@app.get("/graphs/pdf/{graph_date}/{inverter}/{graph_name}", tags = ["Graphs Operations"])
async def get_graphs_pdf(graph_date: str, inverter: str, graph_name: str) -> Response:
  target_date = datetime.strptime(graph_date, "%Y-%m-%d").date()

  loop = asyncio.get_running_loop()

  image_bytes = await loop.run_in_executor(
    None,
    graph_manager.generate_graph_image,
    target_date,
    inverter,
    graph_name,
    "pdf",
  )

  filename = f"{graph_date}_{inverter}_{graph_name}.pdf"

  return Response(
    content = image_bytes,
    media_type = "application/pdf",
    headers = {
      "Content-Disposition": f'inline; filename="{filename}"',
    },
  )

@app.get("/graphs/pdf/{graph_date}", tags = ["Graphs Operations"])
async def get_full_report_pdf(graph_date: str) -> Response:
  target_date = datetime.strptime(graph_date, "%Y-%m-%d").date()

  loop = asyncio.get_running_loop()

  image_bytes = await loop.run_in_executor(None, graph_manager.generate_full_report_pdf, target_date)

  filename = f"deye-{graph_date}.pdf"

  return Response(
    content = image_bytes,
    media_type = "application/pdf",
    headers = {
      "Content-Disposition": f'inline; filename="{filename}"',
    },
  )

@app.get("/graphs/csv/{graph_date}", tags = ["Graphs Operations"])
async def get_graphs_csv(graph_date: str) -> Response:
  target_date = datetime.strptime(graph_date, "%Y-%m-%d").date()

  loop = asyncio.get_running_loop()

  zip_bytes = await loop.run_in_executor(
    None,
    graph_manager.get_zipped_csv,
    target_date,
  )

  filename = f"deye-{graph_date}.zip"

  return Response(
    content = zip_bytes,
    media_type = "application/zip",
    headers = {
      "Content-Disposition": f'attachment; filename="{filename}"',
    },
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

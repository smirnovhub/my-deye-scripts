import sys
import asyncio

from pathlib import Path

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent))

from modules.common_modules import setup_modules

setup_modules()

from deye_proxy.src.config.deye_proxy_config_read_only import DeyeReadOnlyProxyConfig
from deye_proxy.src.deye_proxy_read_only import SolarmanReadOnlyProxy

if __name__ == "__main__":
  # Instantiates and runs the proxy inside the active event loop so internal async primitives
  # (queues, locks, tasks) bind to the same loop as run(); creating the proxy before
  # asyncio.run() can bind them to a different loop and fail with RuntimeError
  async def run_proxy() -> None:
    config = DeyeReadOnlyProxyConfig()

    try:
      proxy = SolarmanReadOnlyProxy(config)
      await proxy.run()
    except Exception as e:
      config.print_usage()
      print(f"\n{e}")

  asyncio.run(run_proxy())

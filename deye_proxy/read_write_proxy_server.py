import sys

from pathlib import Path

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent))

from deye_proxy.src.config.deye_proxy_config import DeyeProxyConfig
from deye_proxy.src.deye_proxy_read_write import SolarmanReadWriteProxy

if __name__ == "__main__":
  config = DeyeProxyConfig()
  config.validate_or_exit()
  proxy = SolarmanReadWriteProxy(config)
  proxy.run()

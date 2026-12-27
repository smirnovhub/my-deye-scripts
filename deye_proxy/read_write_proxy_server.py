import sys

from pathlib import Path

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent))

from deye_proxy.src.config.deye_proxy_config_read_write import DeyeReadWriteProxyConfig
from deye_proxy.src.deye_proxy_read_write import SolarmanReadWriteProxy

if __name__ == "__main__":
  config = DeyeReadWriteProxyConfig()
  proxy = SolarmanReadWriteProxy(config)
  proxy.run()

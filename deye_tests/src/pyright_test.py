import sys

from pathlib import Path

current_path = Path(__file__).resolve().parent
repo_root = current_path.parent.parent
sys.path.append(str(repo_root))

from modules.common_modules import setup_modules

setup_modules()

from deye_tests.src.deye_test_utils import DeyeTestUtils

TOOL_NAME = "pyright"

EXCLUDE_DIRS = [
  "deye_telebot",
  "deye",
  "docker_socket_proxy",
  "docs",
  "modules",
]

def main() -> None:
  result = DeyeTestUtils.run_dir_checks(
    repo_root = repo_root,
    exclude_dirs = EXCLUDE_DIRS,
    test_name = TOOL_NAME,
    base_cmd = [
      TOOL_NAME,
      "--stats",
    ],
  )

  sys.exit(result)

if __name__ == "__main__":
  main()

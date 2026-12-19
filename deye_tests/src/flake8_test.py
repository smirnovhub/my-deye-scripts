import os
import sys

from pathlib import Path

current_path = Path(__file__).resolve().parent
repo_root = current_path.parent.parent
sys.path.append(str(repo_root))

os.chdir(repo_root)

from modules.common_modules import setup_modules

setup_modules()

from deye_tests.src.deye_test_utils import DeyeTestUtils

EXCLUDE_DIRS = [
  "docker_socket_proxy",
  "modules",
]

def main() -> None:
  DeyeTestUtils.run_dir_checks(
    repo_root = repo_root,
    exclude_dirs = EXCLUDE_DIRS,
    test_name = "flake8",
    base_cmd = [
      "flake8",
      "--extend-ignore=E402,E111,E114,E125,E127,E129,E131,E251,E261,E266,E302,E305,E501",
      "--show-source",
      "--statistics",
      "--jobs=1",
      "--extend-exclude=*.tmp.py",
    ],
  )

if __name__ == "__main__":
  main()

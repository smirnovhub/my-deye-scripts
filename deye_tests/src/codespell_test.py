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

def main():
  DeyeTestUtils.run_dir_checks(
    repo_root = repo_root,
    exclude_dirs = EXCLUDE_DIRS,
    test_name = "codespell",
    base_cmd = [
      "codespell",
      "--ignore-words-list=setted",
      "--skip=*.svg,*.pdf,*.log,*.txt,*.csv,*.md,*.rsc",
    ],
  )

if __name__ == "__main__":
  main()

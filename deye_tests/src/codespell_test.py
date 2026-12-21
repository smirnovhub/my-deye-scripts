import sys

from pathlib import Path

current_path = Path(__file__).resolve().parent
repo_root = current_path.parent.parent
sys.path.append(str(repo_root))

from modules.common_modules import setup_modules

setup_modules()

from deye_tests.src.deye_test_utils import DeyeTestUtils

EXCLUDE_DIRS = [
  "docker_socket_proxy",
  "modules",
]

IGNORE_WORDS = [
  "setted",
]

SKIP_PATTERNS = [
  "*.csv",
  "*.log",
  "*.md",
  "*.pdf",
  "*.rsc",
  "*.svg",
  "*.txt",
]

def main() -> None:
  result = DeyeTestUtils.run_dir_checks(
    repo_root = repo_root,
    exclude_dirs = EXCLUDE_DIRS,
    base_cmd = [
      "codespell",
      f"--ignore-words-list={','.join(IGNORE_WORDS)}",
      f"--skip={','.join(SKIP_PATTERNS)}",
    ],
  )

  sys.exit(result)

if __name__ == "__main__":
  main()

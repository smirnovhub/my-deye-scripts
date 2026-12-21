import os
import re
import sys

from pathlib import Path

current_path = Path(__file__).resolve().parent
repo_root = current_path.parent.parent
sys.path.append(str(repo_root))

from modules.common_modules import setup_modules

setup_modules()

from deye_tests.src.deye_test_utils import DeyeTestUtils

TOOL_NAME = "mypy"

EXCLUDE_DIRS = [
  "docker_socket_proxy",
  "docs",
  "modules",
]

def main() -> None:
  base_cmd = [
    TOOL_NAME,
    "--check-untyped-defs",
  ]

  raw_version = os.environ.get("MYPY_PYTHON_VERSION", "").strip()
  if raw_version:
    # Fail fast on malformed version strings instead of silently ignoring them
    if not re.fullmatch(r"\d+\.\d+", raw_version):
      raise ValueError(f"Invalid MYPY_PYTHON_VERSION: {raw_version}. Expected X.Y format.")
    base_cmd.extend(["--python-version", raw_version])

  result = DeyeTestUtils.run_dir_checks(
    repo_root = repo_root,
    exclude_dirs = EXCLUDE_DIRS,
    test_name = TOOL_NAME,
    base_cmd = base_cmd,
  )

  sys.exit(result)

if __name__ == "__main__":
  main()

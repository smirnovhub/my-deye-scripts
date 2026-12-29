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

IGNORE_CODES = [
  "ASYNC230", # Async functions should not open files with blocking methods like `open`
  "BLE001", # Do not catch blind exception: `Exception`
  "I001", # Import block is un-sorted or un-formatted
  "LOG015", # `warning()` call on root logger
  "PIE790", # Unnecessary `pass` statement
  "PLW1510", # `subprocess.run` without explicit `check` argument
  "RUF012", # Mutable default value for class attribute
  "S110", # `try`-`except`-`pass` detected, consider logging the exception
  "SIM102", # Use a single `if` statement instead of nested `if` statements
  "SIM114", # Combine `if` branches using logical `or` operator
  "SIM115", # Use a context manager for opening files
  "UP006", # Use `type` instead of `Type` for type annotation
  "UP007", # Use `X | Y` for type annotations
  "UP035", # `typing.Dict` is deprecated, use `dict` instead
  "UP041", # Replace aliased errors with `TimeoutError`
  "UP045", # Use `X | None` for type annotations
]

EXTENDED_CODES = [
  "Q", # Enforce consistent quote style in strings and docstrings
  "ANN201", # Missing return type annotation for public function
  "ANN202", # Missing return type annotation for public function
  "ANN205", # Missing return type annotation for staticmethod
  "ANN206", # Missing return type annotation for classmethod
]

def main() -> None:
  result = DeyeTestUtils.run_dir_checks(
    repo_root = repo_root,
    exclude_dirs = EXCLUDE_DIRS,
    base_cmd = [
      "ruff",
      "check",
      f"--extend-select={','.join(EXTENDED_CODES)}",
      f"--ignore={','.join(IGNORE_CODES)}",
      "--extend-exclude=*.tmp.py",
    ],
  )

  sys.exit(result)

if __name__ == "__main__":
  main()

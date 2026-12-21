import sys

from pathlib import Path

current_path = Path(__file__).resolve().parent
repo_root = current_path.parent.parent
sys.path.append(str(repo_root))

from modules.common_modules import setup_modules

setup_modules()

from deye_tests.src.deye_test_utils import DeyeTestUtils

TOOL_NAME = "flake8"

EXCLUDE_DIRS = [
  "docker_socket_proxy",
  "modules",
]

def main() -> None:
  ignore_codes = [
    "E111", # Indentation is not a multiple of 4
    "E114", # Indentation is not a multiple of 4 (comment)
    "E125", # Continuation line with same indent as next logical line
    "E127", # Continuation line over-indented for visual indent
    "E129", # Visually indented line with same indent as next logical line
    "E131", # Continuation line unaligned for hanging indent
    "E251", # Unexpected spaces around keyword / parameter equals
    "E261", # At least two spaces before inline comment
    "E266", # Too many leading '#' for block comment
    "E302", # Expected 2 blank lines
    "E305", # Expected 2 blank lines after class or function definition
    "E402", # Module level import not at top of file
    "E501", # Line too long
  ]

  result = DeyeTestUtils.run_dir_checks(
    repo_root = repo_root,
    exclude_dirs = EXCLUDE_DIRS,
    test_name = TOOL_NAME,
    base_cmd = [
      TOOL_NAME,
      f"--extend-ignore={','.join(ignore_codes)}",
      "--show-source",
      "--statistics",
      "--jobs=1",
      "--extend-exclude=*.tmp.py",
    ],
  )

  sys.exit(result)

if __name__ == "__main__":
  main()

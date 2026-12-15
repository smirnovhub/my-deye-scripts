import sys

from pathlib import Path

# Resolve the directory containing this setup module
modules_dir = Path(__file__).parent.resolve()

# List of common modules
modules = [
  'uModbus',
  'pysolarmanv5',
  'pyTelegramBotAPI',
  'suntime',
]

def _append_path(path: Path) -> None:
  """Append a resolved directory path to sys.path if it exists and is not present."""
  if path.exists():
    path_str = str(path.resolve())
    if path_str not in sys.path:
      sys.path.append(path_str)

def setup_modules() -> None:
  """Add all configured local module directories to sys.path."""
  for parent_name in modules:
    _append_path(modules_dir / parent_name)

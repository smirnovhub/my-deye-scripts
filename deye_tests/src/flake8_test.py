import os
import sys
import logging
import subprocess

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
  logging.basicConfig(
    level = logging.INFO,
    format = "[%(asctime)s.%(msecs)03d] [%(levelname)s] %(message)s",
    datefmt = "%Y-%m-%d %H:%M:%S",
  )

  log = logging.getLogger()

  def run_test(path: str):
    target = Path(path)
    if not target.is_dir():
      log.error(f"Directory does not exist: {target}")
      raise FileNotFoundError(f"Directory does not exist: '{target}'")

    commands = [
      "flake8",
      path,
      "--extend-ignore=E402,E111,E114,E125,E127,E129,E131,E251,E261,E266,E302,E305,E501",
      "--show-source",
      "--statistics",
      "--jobs=1",
      "--extend-exclude=*.tmp.py",
    ]

    log.info(f'Running flake8 for {path}...')
    log.info(f'Command to execute: {commands}')

    result = subprocess.run(
      commands,
      capture_output = True,
      text = True,
      encoding = "utf-8",
      errors = "replace",
    )

    output = result.stdout.strip() + '\n' + result.stderr.strip()
    log.info('Command output:')

    for line in output.splitlines():
      log.info(line)

    if result.returncode != 0:
      log.error(f'Command returned non-zero exit code: {result.returncode}. Test failed.')
      sys.exit(1)

  dirs = DeyeTestUtils.get_code_check_dirs(repo_root, EXCLUDE_DIRS, log)

  for dir in dirs:
    run_test(dir)

if __name__ == "__main__":
  main()

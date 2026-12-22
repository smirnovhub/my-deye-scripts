import sys
import time
import datetime
import subprocess

from typing import List
from pathlib import Path

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent.parent))

from modules.common_modules import setup_modules

setup_modules()

from deye.src.utils.deye_utils import DeyeUtils
from deye_telebot.src.test.telebot_test_utils import TelebotTestUtils

start_time = datetime.datetime.now()
scripts = TelebotTestUtils.find_tests()

additional_scripts = TelebotTestUtils.find_tests(pattern = r".*_check(?:s)(?:_\d+)?\.py$")

scripts.extend(additional_scripts)

success: List[str] = []
failed: List[str] = []

for i, script in enumerate(scripts):
  br = '\n' if i > 0 else ''
  print(f"{br}--- RUNNING {i + 1}/{len(scripts)} {script} ---\n")

  time.sleep(3)

  test_start_time = datetime.datetime.now()

  result = subprocess.run([sys.executable, "-u", script])

  t = DeyeUtils.format_timedelta(datetime.datetime.now() - test_start_time, add_seconds = True)
  if result.returncode != 0:
    print(f"\nError: {script} exited with code {result.returncode}. Test failed after {t}")
    failed.append(script)
  else:
    print(f"\n{script}: test completed successfully after {t}")
    success.append(script)

t = DeyeUtils.format_timedelta(datetime.datetime.now() - start_time, add_seconds = True)

if len(success) == 0:
  print(f'\nAll tests failed after {t}')
elif len(success) == len(scripts):
  print(f'\nAll tests completed successfully after {t}')
else:
  print(f'\n{len(failed)} test(s) failed and {len(success)} test(s) completed successfully after {t}\n')
  success_tests = '\n  '.join(success)
  failed_tests = '\n  '.join(failed)
  print(f"Success tests:\n  {success_tests}\n")
  print(f"Failed tests:\n  {failed_tests}")

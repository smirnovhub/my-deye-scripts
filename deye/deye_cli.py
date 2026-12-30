import os
import sys
import logging
import argparse
import traceback

from pathlib import Path
from time import perf_counter
from typing import Callable, List, NoReturn, Optional

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent))

from modules.common_modules import setup_modules

setup_modules()

from common.exceptions.deye_exceptions import DeyeKnownException
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync
from deye.src.commandline.deye_register_processor import DeyeRegisterProcessor
from deye.src.loggers.deye_logger import DeyeLogger
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye.src.utils.deye_utils import DeyeUtils

class DeyeArgumentParser(argparse.ArgumentParser):
  def error(self, message: str) -> NoReturn:
    sys.stderr.write(f"{os.path.basename(__file__)}: error: {message}\n")
    sys.exit(2)

async def main(args_list: Optional[List[str]] = None) -> None:
  parser = DeyeArgumentParser(
    description = "read/write deye parameters",
    formatter_class = lambda prog: argparse.HelpFormatter(prog, max_help_position = 50, width = 100))

  loggers = DeyeLoggers()

  inverters_list: List[str] = []
  for lg in loggers.loggers:
    inverters_list.append(lg.name)

  inverters_str = ",".join(inverters_list)

  def int_range(min_value: int, max_value: int) -> Callable[[str], int]:
    def checker(x: str) -> int:
      val = int(x)
      if val < min_value or val > max_value:
        raise argparse.ArgumentTypeError(f"value must be between {min_value} and {max_value}")
      return val

    return checker

  parser.add_argument("-v", "--verbose-output", action = "store_true", help = "verbose output")
  parser.add_argument("-c", "--caching-time", type = int, default = 3, help = "caching time for requests")
  parser.add_argument("-p", "--print-addresses", action = "store_true", help = "print register addresses")
  parser.add_argument("--connection-timeout", type = int_range(1, 60), default = 10, help = argparse.SUPPRESS)
  parser.add_argument("-i",
                      "--inverter",
                      help = f"specify inverter ({inverters_str})" if loggers.count > 1 else argparse.SUPPRESS,
                      default = loggers.master.name)
  parser.add_argument("-a", "--get-all", action = "store_true", help = "get all parameters")
  parser.add_argument("-o",
                      "--only-accumulated",
                      action = "store_true",
                      help = "get only accumulated parameters for all inverters")
  parser.add_argument("-t", "--test", action = "store_true", help = "get test registers")
  parser.add_argument("--get-all-read-only", action = "store_true", help = "get all read only parameters")
  parser.add_argument("--get-all-read-write", action = "store_true", help = "get all read/write parameters")

  current = perf_counter()

  processor = DeyeRegisterProcessor()

  try:
    processor.add_command_line_parameters(parser)
    create_processor = perf_counter() - current
    current = perf_counter()

    args = parser.parse_args(args = args_list)

    if args.verbose_output:
      logging.basicConfig(
        level = logging.INFO,
        format = "[%(asctime)s.%(msecs)03d] [%(levelname)s] %(message)s",
        datefmt = DeyeUtils.time_format_str,
      )

    if args.inverter:
      inverters = str(args.inverter).strip().split(",")
    else:
      inverters = [loggers.master.name]

    loggers_list: List[DeyeLogger] = []

    for inverter in inverters:
      if not inverter:
        continue

      logger = loggers.get_logger_by_name(inverter)
      if logger is None:
        parser.error(f"Inverter '{inverter}' is unknown. Pls use these: {inverters_str}")
        sys.exit()
      else:
        loggers_list.append(logger)

    loggers_list.sort(key = lambda logger: logger.name)

    argv = args_list if args_list is not None else sys.argv[1:]

    has_values = any(type(e) is str or type(e) is int or (type(e) is bool and e) for e in vars(args).values())

    if not argv or not has_values:
      parser.print_help()
      sys.exit()

    parse_inverters = perf_counter() - current
    current = perf_counter()

    current = perf_counter()

    check_parameters = 0.0
    enqueue_registers = 0.0
    process_registers = 0.0
    process_parameters = 0.0

    if processor.check_parameters(parser, args):
      check_parameters = perf_counter() - current
      current = perf_counter()
      processor.enqueue_registers(args, loggers = loggers_list)
      enqueue_registers = perf_counter() - current
      current = perf_counter()
      await processor.process_registers()
      process_registers = perf_counter() - current
      current = perf_counter()
      await processor.process_parameters(args)
      process_parameters = perf_counter() - current
      current = perf_counter()
  except DeyeKnownException as e:
    print(f"{os.path.basename(__file__)}: An exception occurred: {e}")
    sys.exit(1)
  except Exception as e:
    callstack = traceback.format_exc()
    print(f"{os.path.basename(__file__)}: An exception occurred: {e}\n{callstack}")
    sys.exit(1)
  finally:
    processor.disconnect()
    await HttpSessionSingletonAsync.close_session()

  disconnect = perf_counter() - current

  total = create_processor + parse_inverters + check_parameters + \
    enqueue_registers + process_registers + process_parameters + disconnect

  if False:
    print(f"create processor took   : {round(create_processor, 3):.3f} s")
    print(f"parse invertors took    : {round(parse_inverters, 3):.3f} s")
    print(f"check parameters took   : {round(check_parameters, 3):.3f} s")
    print(f"enqueue registers took  : {round(enqueue_registers, 3):.3f} s")
    print(f"process registers took  : {round(process_registers, 3):.3f} s")
    print(f"process parameters took : {round(process_parameters, 3):.3f} s")
    print(f"disconnect took         : {round(disconnect, 3):.3f} s")
    print(f"total took              : {round(total, 3):.3f} s")

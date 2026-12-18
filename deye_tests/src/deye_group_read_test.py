import os
import sys
import asyncio
import logging

from pathlib import Path
from typing import Any, Dict, List

current_path = Path(__file__).parent.resolve()

os.chdir(current_path)
sys.path.append(str(current_path.parent.parent))

from modules.common_modules import setup_modules

setup_modules()

from deye.src.utils.deye_utils import DeyeUtils
from deye.src.utils.deye_test_helper import DeyeTestHelper
from deye.src.utils.deye_test_helper import DeyeRegisterRandomValue
from deye.src.solarman.server.solarman_test_server import SolarmanTestServer
from deye.src.registers.enum.deye_register_average_type import DeyeRegisterAverageType
from deye.src.registers.deye_registers import DeyeRegisters
from deye.src.loggers.deye_loggers import DeyeLoggers
from deye_tests.src.deye_test_utils import DeyeTestUtils

from deye.deye_cli import main as deye_main

async def main_test_logic(
  servers: List[SolarmanTestServer],
  log: logging.Logger,
):
  loggers = DeyeLoggers()
  registers = DeyeRegisters()

  registers_to_skip = [
    registers.grid_state_register.name,
    registers.inverter_system_time_diff_register.name,
    registers.parallel_mode_register.name,
    registers.time_of_use_register.name,
  ]

  def generate_random_register_values(server: SolarmanTestServer) -> Dict[str, Any]:
    random_values: Dict[str, Any] = {}
    randoms: List[DeyeRegisterRandomValue] = []

    server.clear_registers_status()

    for register in registers.all_registers:
      if register.name in registers_to_skip:
        log.info(f"Skipped register '{register.name}' with type {type(register).__name__}")
        continue

      if register.avg_type == DeyeRegisterAverageType.only_master and server.name != loggers.master.name:
        log.info(f"Skipped register '{register.name}' with type {type(register).__name__}")
        continue

      log.info(f"Processing register '{register.name}' with type {type(register).__name__}")

      random_value = DeyeTestHelper.get_random_by_register_type(register, randoms)
      if random_value is None or random_value.register.address <= 0:
        log.info(f"Register '{register.name}' is skipped")
        continue

      randoms.append(random_value)
      random_values[register.name] = random_value.value

      suffix = f' {register.suffix}'.rstrip()

      log.info(f"Generated random value for register '{register.name}' is {random_value.value}{suffix}...")

      server.set_register_values(random_value.register.addresses, random_value.values)

    return random_values

  async def run_command(cmds: List[str]) -> str:
    fake_args = [
      '-v',
      '--connection-timeout',
      '1',
      '-c 0',
    ]

    fake_args.extend(cmds)

    log.info(f'Command to execute: {" ".join(fake_args)}')

    async with DeyeTestUtils.collect_output() as buffer:
      try:
        await deye_main(fake_args)
      except SystemExit:
        pass
      output = buffer.getvalue().strip()

    log.info(f'Command output:')

    for line in output.splitlines():
      log.info(line)

    if 'exception' in output or 'error' in output:
      log.error('An exception occurred.')
      sys.exit(1)

    return output

  def check_results(server: SolarmanTestServer, output: str, random_values: Dict[str, Any]):
    for register in registers.all_registers:
      if register.address <= 0:
        log.info(f"Skipped register '{register.name}' with address {register.address}")
        continue

      if register.name in registers_to_skip:
        log.info(f"Skipped register '{register.name}' with type {type(register).__name__}")
        continue

      if (register.avg_type == DeyeRegisterAverageType.only_master
          or register.avg_type == DeyeRegisterAverageType.fake_accumulate) and server.name != loggers.master.name:
        log.info(f"Skipped register '{register.name}' with type {type(register).__name__}")
        continue

      if not server.is_registers_readed(register.address, register.quantity):
        log.error(f"No request for read on the server side after reading '{register.name}'")
        sys.exit(1)

      suffix = f' {register.suffix}'.rstrip()
      random_value = random_values.get(register.name, 0)
      name = f'{server.name}_{register.name} = {random_value}{suffix}'.strip()

      log.info(f"Finding '{name}'...")

      if name not in output:
        log.error('Register or value not found. Test failed')
        sys.exit(1)
      else:
        log.info('Register and value found')

  for server in servers:
    random_values = generate_random_register_values(server)
    output = await run_command([f"--get-{r.name.replace('_', '-')}"
                                for r in registers.all_registers] + [f'-i {server.name}'])
    check_results(server, output, random_values)

    random_values = generate_random_register_values(server)
    output = await run_command(['-a', f'-i {server.name}'])
    check_results(server, output, random_values)

    log.info('All registers and values found. Test is ok')

async def main():
  DeyeTestUtils.setup_test_environment(log_name = Path(__file__).stem)

  logging.basicConfig(
    level = logging.INFO,
    format = "[%(asctime)s.%(msecs)03d] [%(levelname)s] %(message)s",
    datefmt = DeyeUtils.time_format_str,
  )

  log = logging.getLogger()
  loggers = DeyeLoggers()

  if not loggers.is_test_loggers:
    log.error('ERROR: your loggers are not test loggers')
    sys.exit(1)

  async with DeyeTestUtils.solarman_servers(loggers.loggers) as servers:
    await main_test_logic(
      servers = servers,
      log = log,
    )

if __name__ == "__main__":
  asyncio.run(main())

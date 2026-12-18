from dataclasses import dataclass

from common.current_limit.current_limit_settings_dto import CurrentLimitSettingsDto
from common.current_limit.current_limit_config_dto import CurrentLimitConfigDto
from common.blackout.outage.outage_grid_state import OutageGridState
from common.blackout.kyivstar_ups_soc_state import KyivstarUpsSocState

@dataclass
class CurrentLimitDataHolder:
  config: CurrentLimitConfigDto
  settings: CurrentLimitSettingsDto
  grid_state: OutageGridState
  ups_soc_state: KyivstarUpsSocState

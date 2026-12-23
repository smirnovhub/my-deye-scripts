from typing import List

from deye.src.registers.deye_registers import DeyeRegisters
from deye_web.src.front.selections.deye_web_time_of_use_soc_section import DeyeWebTimeOfUseSocSection
from deye_web.src.front.selections.deye_web_time_of_use_power_section import DeyeWebTimeOfUsePowerSection
from deye_web.src.front.selections.deye_web_max_charge_current_section import DeyeWebMaxChargeCurrentSection
from deye_web.src.front.selections.deye_web_grid_reconnection_time_section import DeyeWebGridReconnectionTimeSection
from deye_web.src.front.selections.deye_web_grid_peak_shaving_power_section import DeyeWebGridPeakShavingPowerSection
from deye_web.src.front.selections.deye_web_grid_connect_voltage_low_section import DeyeWebGridConnectVoltageLowSection
from deye_web.src.front.selections.deye_web_grid_charging_start_soc_section import DeyeWebGridChargingStartSocSection
from deye_web.src.front.selections.deye_web_grid_charge_current_section import DeyeWebGridChargeCurrentSection
from deye_web.src.front.selections.deye_web_gen_peak_shaving_power_section import DeyeWebGenPeakShavingPowerSection
from deye_web.src.front.selections.deye_web_gen_charge_current_section import DeyeWebGenChargeCurrentSection
from deye_web.src.front.info.deye_web_total_section import DeyeWebTotalSection
from deye_web.src.front.info.deye_web_today_section import DeyeWebTodaySection
from deye_web.src.front.info.deye_web_settings_section import DeyeWebSettingsSection
from deye_web.src.front.info.deye_web_info_section import DeyeWebInfoSection
from deye_web.src.front.info.deye_web_bms_section import DeyeWebBmsSection
from deye_web.src.front.deye_web_sections_holder_base import DeyeWebSectionsHolderBase
from deye_web.src.front.deye_web_base_section import DeyeWebBaseSection
from deye_web.src.front.custom.deye_web_service_section import DeyeWebServiceSection
from deye_web.src.front.custom.deye_web_forecast_section import DeyeWebForecastSection
from common.utils.simple_singleton import singleton

@singleton
class DeyeWebSectionsHolder(DeyeWebSectionsHolderBase):
  def build_sections(self, registers: DeyeRegisters) -> List[DeyeWebBaseSection]:
    return [
      DeyeWebInfoSection(registers),
      DeyeWebTodaySection(registers),
      DeyeWebTotalSection(registers),
      DeyeWebSettingsSection(registers),
      DeyeWebForecastSection(registers),
      DeyeWebGridChargingStartSocSection(registers),
      DeyeWebTimeOfUseSocSection(registers),
      DeyeWebTimeOfUsePowerSection(registers),
      DeyeWebMaxChargeCurrentSection(registers),
      DeyeWebGridChargeCurrentSection(registers),
      DeyeWebGenChargeCurrentSection(registers),
      DeyeWebGridPeakShavingPowerSection(registers),
      DeyeWebGenPeakShavingPowerSection(registers),
      DeyeWebGridReconnectionTimeSection(registers),
      DeyeWebGridConnectVoltageLowSection(registers),
      DeyeWebBmsSection(registers),
      DeyeWebServiceSection(),
    ]

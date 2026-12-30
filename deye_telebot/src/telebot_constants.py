from datetime import timedelta

class TelebotConstants:
  default_title = "Inverter"
  today_stat_title = "Today stat"
  total_stat_title = "Total stat"
  undo_button_name = "Undo"
  sync_inverter_time_button_name = "Sync inverter time"
  undo_button_remove_delay = timedelta(seconds = 5)
  inverter_system_time_need_sync_difference = timedelta(minutes = 3)
  inverter_system_time_too_big_difference = timedelta(minutes = 15)
  buttons_remove_delay = timedelta(seconds = 0)
  git_repository_remote_check_period = timedelta(hours = 24)
  git_repository_local_check_period = timedelta(hours = 12)
  data_dir = "data/{0}"

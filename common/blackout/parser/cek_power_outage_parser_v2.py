import re

from typing import List, Optional
from datetime import datetime, time, timedelta

from common.blackout.outage.power_outage_data import PowerOutageData
from common.blackout.outage.power_outage_data import PowerOutageEvent
from common.blackout.outage.power_outage_data import PowerOutageGroupData
from common.blackout.outage.power_outage_data import PowerProviderRule

class CekPowerOutageParserV2:
  def __init__(self) -> None:
    self._group_patterns = [
      re.compile(r"(?<![\d.])(?P<group>\d{1,2}\.\d)(?![\d.])(?!\s*\)?\s*год(?:ин[аи]?)?\b)", re.IGNORECASE),
      re.compile(r"(?<![\d.])(?P<group>\d{1,2})(?!(?:\d|\.\d))\s+(?:черг|груп)[аи]", re.IGNORECASE),
      re.compile(r"(?:черг|груп)[аи]\s+(?<![\d.])(?P<group>\d{1,2})(?!(?:\d|\.\d))", re.IGNORECASE),
    ]

    self._time_pattern = re.compile(r"(?<!\d)(?P<from>\d{1,2}:\d{1,2}).+?(?P<to>\d{1,2}:\d{1,2})(?!\d)")

    self._monthes_map = {
      1: r"с(і|i)ч(ня|ень)",
      2: r"лют(ого|ий)",
      3: r"берез(ня|ень)",
      4: r"кв(і|i)т(ня|ень)",
      5: r"трав(ня|ень)",
      6: r"черв(ня|ень)",
      7: r"лип(ня|ень)",
      8: r"серп(ня|ень)",
      9: r"верес(ня|ень)",
      10: r"жовт(ня|ень)",
      11: r"листопа(д|да)",
      12: r"груд(ня|ень)"
    }

    monthes_list = list(self._monthes_map.values())
    self._date_patterns = [
      # Matches YYYY-MM-DD or YYYY.MM.DD formats
      re.compile(r"(?<!\d)(?P<year>\d{4})([-.])(?P<month>\d{1,2})\2(?P<day>\d{1,2})(?!\d)"),
      # Matches DD-MM-YYYY or DD.MM.YYYY formats
      re.compile(r"(?<!\d)(?P<day>\d{1,2})([-.])(?P<month>\d{1,2})\2(?P<year>\d{4})(?!\d)"),
      # Matches textual day and month name format
      re.compile(r"(?P<day>\d{1,2})\s+(?P<month_name>" + "|".join(monthes_list) + r")\b", re.IGNORECASE),
    ]

    self._power_provider_rules = [
      PowerProviderRule(name = "CEK", keywords = ["цек", "цэк"]),
      PowerProviderRule(name = "DTEK", keywords = ["дтек", "дтэк"]),
    ]

  def parse(self, text: str) -> PowerOutageEvent:
    """Parses the given outage schedule text and converts it into a structured PowerOutageEvent object.

    Args:
        text (str): Raw text of the outage schedule message, typically containing multiple groups and time ranges.

    Returns:
        PowerOutageEvent: A structured representation of the parsed power outage schedule
            for a specific date, containing all detected outage groups and their time intervals.
    """
    result: List[PowerOutageGroupData] = []

    # Split text into clean non-empty lines
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    current_groups: List[str] = []
    current_times: List[PowerOutageData] = []

    event_date = self.get_event_date(text)

    for line in lines:
      # Find all group numbers mentioned in the line across supported patterns
      found_groups: List[str] = []
      for pattern in self._group_patterns:
        for match in pattern.finditer(line):
          grp = match.group("group")
          if grp not in found_groups:
            found_groups.append(grp)

      if found_groups:
        # Save previous group blocks if they contain data
        if current_groups and current_times:
          total = sum((t.length for t in current_times), timedelta())
          for grp in current_groups:
            result.append(PowerOutageGroupData(
              group = grp,
              times = list(current_times),
              total = total,
            ))

        current_groups = found_groups
        current_times = []

      # Skip processing if no active groups have been detected yet
      if not current_groups:
        continue

      # Find all time ranges on the line (supports multiple intervals on the same line)
      for time_match in self._time_pattern.finditer(line):
        start = time_match.group("from")
        end = time_match.group("to")

        # Handle midnight edge cases where end time represents the end of the day
        is_midnight = end in ("00:00", "24:00")
        if is_midnight:
          end = "00:00"

        start_dt = datetime.combine(event_date, self._parse_hh_mm(start))
        end_dt = datetime.combine(event_date, self._parse_hh_mm(end))

        if is_midnight:
          end_dt += timedelta(days = 1)

        current_times.append(PowerOutageData(
          start = start_dt,
          end = end_dt,
          length = end_dt - start_dt,
        ))

    # Append the final group blocks after finishing the loop
    if current_groups and current_times:
      total = sum((t.length for t in current_times), timedelta())
      for grp in current_groups:
        result.append(PowerOutageGroupData(
          group = grp,
          times = list(current_times),
          total = total,
        ))

    def get_group_sort_key(group_name: str) -> tuple[int, tuple[int, ...], str]:
      # Parse dotted or integer group numbers numerically; fall back to string order
      parts = group_name.split(".")
      if all(part.isdigit() for part in parts):
        return (0, tuple(int(part) for part in parts), group_name)
      return (1, (), group_name)

    # Sort numeric groups naturally (e.g., 1.1, 2.1, ..., 10.1)
    result.sort(key = lambda x: get_group_sort_key(x.group))

    return PowerOutageEvent(
      date = event_date,
      groups = result,
      total_outage = sum((g.total for g in result), timedelta(0)),
    )

  def _parse_hh_mm(self, value: str) -> time:
    # Support single-digit hours and minutes across all Python versions
    parts = value.split(":")
    hour = int(parts[0])
    minute = int(parts[1]) if len(parts) > 1 else 0
    return time(hour = hour, minute = minute)

  def get_event_date(self, text: str) -> datetime:
    """Extracts the date of the outage event from the provided text.

    The method searches the text for a day number and a month name.
    If a date is found, the corresponding day and month values are
    used to build a datetime object for the current year.
    If no date is found, the current system date is returned.

    Args:
        text (str): The raw text that may contain a date reference.

    Returns:
        datetime: A datetime object representing the detected or current date.
    """
    now = datetime.now()
    year = now.year
    month = now.month
    day = now.day

    for pattern in self._date_patterns:
      match = pattern.search(text)
      if match:
        groups = match.groupdict()

        # Handle numeric date formats with year, month, and day
        if groups.get("year") and groups.get("month") and groups.get("day"):
          return datetime(int(groups["year"]), int(groups["month"]), int(groups["day"]))

        # Handle textual day and month name format
        if groups.get("day") and groups.get("month_name"):
          day_val = int(groups["day"])
          month_str = groups["month_name"]
          month_val = month

          for key, value in self._monthes_map.items():
            if re.match(value, month_str, re.IGNORECASE):
              month_val = key
              break

          return datetime(year, month_val, day_val)

    return datetime(year, month, day)

  def get_power_provider(self, text: str) -> Optional[str]:
    best_pos: Optional[int] = None
    best_prefix: Optional[str] = None

    # Find the provider whose keyword appears earliest in the lowercased text
    text = text.lower()
    for rule in self._power_provider_rules:
      pos = min((idx for word in rule.keywords if (idx := text.find(word)) >= 0), default = -1)
      if pos >= 0 and (best_pos is None or pos < best_pos):
        best_pos = pos
        best_prefix = rule.name

    return best_prefix

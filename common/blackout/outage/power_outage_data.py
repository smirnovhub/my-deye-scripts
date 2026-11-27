from typing import List
from datetime import datetime, timedelta
from dataclasses import dataclass

@dataclass
class PowerProviderRule:
  name: str
  keywords: List[str]

@dataclass
class PowerOutageData:
  """Represents a single time interval in the schedule.

  Attributes:
      start (datetime): Start datetime of the interval.
      end (datetime): End datetime of the interval.
      length (timedelta): Duration of the interval, calculated as end - start.
        Special handling:
            - If the interval ends at '24:00'/'24:00:00', it is normalized to
              '23:59:59' and one extra second is added to length.
  """
  start: datetime
  end: datetime
  length: timedelta

@dataclass
class PowerOutageGroupData:
  """Represents a power outage schedule for a specific group.

  Attributes:
      group (str): Identifier of the group, e.g., '1.1' or '2.3'.
      times (List[PowerOutageData]): List of all time intervals for this group.
      total (timedelta): Total duration of all intervals combined.
  """
  group: str
  times: List[PowerOutageData]
  total: timedelta

@dataclass
class PowerOutageEvent:
  """Represents a power outage event for a specific date.

  Attributes:
      date (datetime): Planned date of the power outage event.
      groups (List[PowerOutageGroupData]): A list of group-specific outage data 
          entries associated with this date, where each group contains detailed 
          schedule information (e.g., time intervals of power loss).
      total_outage (timedelta): Total cumulative duration of power outages 
          for this event.
  """
  date: datetime
  groups: List[PowerOutageGroupData]
  total_outage: timedelta

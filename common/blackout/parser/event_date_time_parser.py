import re

from datetime import datetime, timedelta
from deye_utils import DeyeUtils

class EventDateTimeParser:
  """Parser for extracting and validating date and time information from text.

  This class provides methods to parse text containing date and/or time strings
  in various formats, validate the extracted components, and return a standardized
  datetime string according to `DeyeUtils.time_format_str`.

  It supports:
      - Full date and time: YYYY-MM-DD HH[:MM[:SS]]
      - Partial date and time: MM-DD HH[:MM[:SS]] or DD HH[:MM[:SS]]
      - Time only: HH[:MM[:SS]]

  The parser automatically fills missing date components with the current date,
  and missing time components with zeros. It can optionally adjust the day if
  the resulting datetime is earlier than the current time.
  """

  DAY_REGEXP = r'(?P<day>\d{1,2})'
  MONTH_REGEXP = r'(?P<month>\d{1,2})'
  YEAR_REGEXP = r'(?P<year>\d{4})'
  TIME_REGEXP = r'(?P<hour>\d{1,2})(:(?P<minute>\d{1,2})(:(?P<second>\d{1,2}))?)?'

  PATTERNS = [
    (re.compile(rf'{YEAR_REGEXP}-{MONTH_REGEXP}-{DAY_REGEXP}\s+{TIME_REGEXP}'), False),
    (re.compile(rf'{MONTH_REGEXP}-{DAY_REGEXP}\s+{TIME_REGEXP}'), False),
    (re.compile(rf'{DAY_REGEXP}\s+{TIME_REGEXP}'), False),
    (re.compile(TIME_REGEXP), True),
  ]

  @staticmethod
  def parse(text: str) -> datetime:
    """Parses a date and time string in various supported formats.

    The method tries to match the input text against several regular expressions
    to extract date and time components.  
    It supports the following formats:
      - YYYY-MM-DD HH[:MM[:SS]]
      - MM-DD HH[:MM[:SS]]
      - DD HH[:MM[:SS]]
      - HH[:MM[:SS]]

    Args:
        text (str): Input text containing a date and/or time string.

    Returns:
        str: The formatted result returned by `handle_time_parsing_result()`.

    Raises:
        Exception: If the text does not match any of the supported date/time formats.
    """
    for pattern, can_correct_day in EventDateTimeParser.PATTERNS:
      if match := pattern.match(text):
        return EventDateTimeParser._handle_time_parsing_result(match, can_correct_day)

    raise ValueError(f'Wrong date/time format')

  @staticmethod
  def _handle_time_parsing_result(
    match: re.Match,
    can_correct_day: bool = False,
  ) -> datetime:
    """Processes a regex match object containing date and/or time components and returns a validated datetime string.

    The method extracts year, month, day, hour, minute, and second from the match object.
    Missing components are filled with current date values (for year, month, day) or zeros (for hour, minute, second).

    It performs validation to ensure:
        - year is greater or equal to the current year,
        - month is in 1..12,
        - day is in 1..31,
        - hour is in 0..23,
        - minute and second are in 0..59.

    If the resulting datetime is earlier than the current time:
        - If can_correct_day is False, an Exception is raised.
        - If can_correct_day is True, one day is added to the datetime.
          If it is still earlier than now, an Exception is raised.

    Args:
        match (re.Match): Regex match object containing named groups for date and time components.
        can_correct_day (bool, optional): Whether to automatically adjust the day if the parsed datetime is in the past. Defaults to False.

    Returns:
        str: A formatted datetime string according to `DeyeUtils.time_format_str`.

    Raises:
        Exception: If any component is out of valid range or if the resulting datetime is before the current time
                   and cannot be corrected.
    """
    now = datetime.now()
    groups = match.groupdict()

    # Extract values with default fallbacks
    year = int(groups['year']) if groups.get('year') else now.year
    month = int(groups['month']) if groups.get('month') else now.month
    day = int(groups['day']) if groups.get('day') else now.day
    hour = int(groups['hour']) if groups.get('hour') else 0
    minute = int(groups['minute']) if groups.get('minute') else 0
    second = int(groups['second']) if groups.get('second') else 0

    # Validate ranges
    if year < now.year:
      raise ValueError(f'Year ({year}) should be greater or equal to {now.year}')
    elif not (1 <= month <= 12):
      raise ValueError(f'Month ({month}) should be from 1 to 12')
    elif not (1 <= day <= 31):
      raise ValueError(f'Day ({day}) should be from 1 to 31')
    elif not (0 <= hour <= 23):
      raise ValueError(f'Hour ({hour}) should be from 0 to 23')
    elif not (0 <= minute <= 59):
      raise ValueError(f'Minute ({minute}) should be from 0 to 59')
    elif not (0 <= second <= 59):
      raise ValueError(f'Second ({second}) should be from 0 to 59')

    try:
      dt = datetime(year, month, day, hour, minute, second)
    except ValueError as e:
      raise ValueError(f'Invalid date or time values: {e}')

    # Ensure the date is in the future
    if dt < now:
      if not can_correct_day:
        raise ValueError(f'Date/time ({dt.strftime(DeyeUtils.time_format_str)}) should be greater than current time')

      dt += timedelta(days = 1)
      if dt < now:
        raise ValueError(f'Date/time ({dt.strftime(DeyeUtils.time_format_str)}) should be greater than current time')

    return dt

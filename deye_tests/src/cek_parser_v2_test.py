import sys
from typing import Tuple
import unittest

from pathlib import Path
from datetime import datetime, timedelta

current_path = Path(__file__).resolve().parent
sys.path.append(str(current_path.parent.parent))

from common.blackout.outage.power_outage_data import PowerOutageData
from common.blackout.outage.power_outage_data import PowerOutageEvent
from common.blackout.outage.power_outage_data import PowerOutageGroupData
from common.blackout.parser.cek_power_outage_parser_v2 import CekPowerOutageParserV2

class TestCekPowerOutageParserV2(unittest.TestCase):
  def setUp(self) -> None:
    self.parser = CekPowerOutageParserV2()

  def test_single_group_multiline_intervals_and_midnight(self) -> None:
    text = ("гпв на 28 листопада:\n"
            "📌 1 черга: ✔️ 00:00 - 02:00; ✔️ 10:00 - 14:00;\n"
            "✔️ 22:00 - 24:00.")
    event = self.parser.parse(text)

    self.assertIsInstance(event, PowerOutageEvent)
    self.assertEqual(event.date, datetime(datetime.now().year, 11, 28))
    self.assertEqual(len(event.groups), 1)

    grp = event.groups[0]
    self.assertIsInstance(grp, PowerOutageGroupData)
    self.assertEqual(grp.group, "1")
    self.assertEqual(len(grp.times), 3)
    self.assertEqual(grp.total, timedelta(hours = 8))
    self.assertEqual(event.total_outage, timedelta(hours = 8))

    self.assertIsInstance(grp.times[0], PowerOutageData)
    self.assertEqual(grp.times[0].start, datetime(datetime.now().year, 11, 28, 0, 0))
    self.assertEqual(grp.times[0].end, datetime(datetime.now().year, 11, 28, 2, 0))
    self.assertEqual(grp.times[0].length, timedelta(hours = 2))

    # Check 24:00 rolls over cleanly to next day midnight
    self.assertEqual(grp.times[2].start, datetime(datetime.now().year, 11, 28, 22, 0))
    self.assertEqual(grp.times[2].end, datetime(datetime.now().year, 11, 29, 0, 0))
    self.assertEqual(grp.times[2].length, timedelta(hours = 2))

  def test_fractional_groups_do_not_leak_trailing_digit(self) -> None:
    text = ("гпв на 28 листопада:\n"
            "📌 2.2 черга:\n"
            "✔️ 03:00 - 08:00;\n"
            "✔️ 13:00 - 18:00;\n"
            "✔️ 23:00 - 24:00.\n"
            "📌 6.2 черга:\n"
            "✔️ 05:00 - 10:00;\n"
            "✔️ 15:00 - 20:00;")
    event = self.parser.parse(text)

    group_names = [g.group for g in event.groups]
    self.assertEqual(group_names, ["2.2", "6.2"])

    by_group = {g.group: g for g in event.groups}
    self.assertEqual(by_group["2.2"].total, timedelta(hours = 11))
    self.assertEqual(by_group["6.2"].total, timedelta(hours = 10))
    self.assertEqual(event.total_outage, timedelta(hours = 21))

  def test_two_digit_prefix_and_group_formats(self) -> None:
    text = ("15.7 черга: 01:00 - 03:00\n"
            "12 група: 04:00 - 06:30\n"
            "група 8: 08:00 - 09:00")
    event = self.parser.parse(text)

    by_group = {g.group: g for g in event.groups}
    self.assertIn("15.7", by_group)
    self.assertIn("12", by_group)
    self.assertIn("8", by_group)
    self.assertEqual(by_group["15.7"].total, timedelta(hours = 2))
    self.assertEqual(by_group["12"].total, timedelta(hours = 2, minutes = 30))
    self.assertEqual(by_group["8"].total, timedelta(hours = 1))

  def test_multiple_groups_on_single_line_share_intervals(self) -> None:
    text = "групи 1.1 та 1.2: 06:00 - 09:00; 18:00 - 20:00"
    event = self.parser.parse(text)

    self.assertEqual([g.group for g in event.groups], ["1.1", "1.2"])
    for grp in event.groups:
      self.assertEqual(len(grp.times), 2)
      self.assertEqual(grp.total, timedelta(hours = 5))
    self.assertEqual(event.total_outage, timedelta(hours = 10))

  def test_date_formats_and_fallback(self) -> None:
    iso_event = self.parser.parse("2026-11-28\n1 черга: 01:00 - 02:00")
    self.assertEqual(iso_event.date, datetime(2026, 11, 28))

    dmy_event = self.parser.parse("28.11.2026\n1 черга: 01:00 - 02:00")
    self.assertEqual(dmy_event.date, datetime(2026, 11, 28))

    now_day = datetime.now().replace(hour = 0, minute = 0, second = 0, microsecond = 0)
    fallback_event = self.parser.parse("1 черга: 01:00 - 02:00")
    self.assertEqual(fallback_event.date, now_day)

  def test_empty_and_no_interval_text(self) -> None:
    empty_event = self.parser.parse("")
    self.assertEqual(empty_event.groups, [])
    self.assertEqual(empty_event.total_outage, timedelta(0))

    no_times_event = self.parser.parse("1 черга:\n2 черга:")
    self.assertEqual(no_times_event.groups, [])
    self.assertEqual(no_times_event.total_outage, timedelta(0))

  def test_numeric_group_sorting_with_custom_key(self) -> None:
    # Verify natural numeric ordering when sorting key is applied
    text = ("10.1 черга: 01:00 - 02:00\n"
            "2.1 черга: 01:00 - 03:00\n"
            "1.1 черга: 01:00 - 04:00")
    event = self.parser.parse(text)

    def sort_key(g: PowerOutageGroupData) -> Tuple[int, Tuple[int, ...], str]:
      parts = g.group.split(".")
      if all(p.isdigit() for p in parts):
        return (0, tuple(int(p) for p in parts), g.group)
      return (1, (), g.group)

    sorted_names = [g.group for g in sorted(event.groups, key = sort_key)]
    self.assertEqual(sorted_names, ["1.1", "2.1", "10.1"])

  def test_duration_summaries_with_god_and_godyn_variants(self) -> None:
    # Ensure fractional hour summaries do not create bogus outage groups
    text = ("🔹 1.1: 07:00–10:30, 16:00–19:30 (7 год)\n"
            "🔹 3.1: 00:00–01:30, 07:00–10:30, 16:00–22:30 (11.5 год)\n"
            "🔹 5.1, 6.1: 01:00–04:30, 10:00–13:30, 19:00–22:30 (10.5 годин)\n"
            "🔹 7.1: 10:00–13:30, 19:00–24:00 (8.5 година)\n"
            "🔹 13.1, 14.1: 00:00–04:30, 07:00–13:30, 16:00–22:30 (17.5 години)")
    event = self.parser.parse(text)
    group_ids = [g.group for g in event.groups]

    self.assertNotIn("11.5", group_ids)
    self.assertNotIn("10.5", group_ids)
    self.assertNotIn("8.5", group_ids)
    self.assertNotIn("17.5", group_ids)
    self.assertEqual(group_ids, ["1.1", "3.1", "5.1", "6.1", "7.1", "13.1", "14.1"])

  def test_shared_intervals_across_multiple_groups_on_one_line(self) -> None:
    # Each group on the shared line receives a copy of the intervals
    text = "🔹 13.1, 14.1: 00:00–04:30, 07:00–13:30 (11 год)"
    event = self.parser.parse(text)

    self.assertEqual(len(event.groups), 2)
    g13, g14 = event.groups

    self.assertEqual(g13.group, "13.1")
    self.assertEqual(g14.group, "14.1")
    self.assertEqual(g13.total, timedelta(hours = 11))
    self.assertEqual(g14.total, timedelta(hours = 11))
    self.assertEqual(event.total_outage, timedelta(hours = 22))
    self.assertIsNot(g13.times, g14.times)

  def test_various_dashes_and_word_separators_in_time_ranges(self) -> None:
    text = ("1 черга: 01:00 - 02:30\n"
            "2 черга: 03:00–04:15\n"
            "3 черга: 05:00—06:45\n"
            "4 черга: 07:00 до 08:20")
    event = self.parser.parse(text)
    by_group = {g.group: g for g in event.groups}

    self.assertEqual(by_group["1"].total, timedelta(hours = 1, minutes = 30))
    self.assertEqual(by_group["2"].total, timedelta(hours = 1, minutes = 15))
    self.assertEqual(by_group["3"].total, timedelta(hours = 1, minutes = 45))
    self.assertEqual(by_group["4"].total, timedelta(hours = 1, minutes = 20))

  def test_midnight_24_00_and_00_00_end_times(self) -> None:
    text = ("1.1 черга: 21:00 - 24:00\n"
            "2.1 черга: 22:00 - 00:00")
    event = self.parser.parse(text)
    by_group = {g.group: g for g in event.groups}

    self.assertEqual(by_group["1.1"].times[0].end.hour, 0)
    self.assertEqual(by_group["1.1"].times[0].end.minute, 0)
    self.assertEqual(by_group["1.1"].total, timedelta(hours = 3))

    self.assertEqual(by_group["2.1"].times[0].end.hour, 0)
    self.assertEqual(by_group["2.1"].times[0].end.minute, 0)
    self.assertEqual(by_group["2.1"].total, timedelta(hours = 2))

  def test_ukrainian_month_names_and_case_insensitivity(self) -> None:
    cases = [
      ("графік на 15 січня\n1 черга: 08:00 - 10:00", 1, 15),
      ("графік на 3 ЛЮТОГО\n1 черга: 08:00 - 10:00", 2, 3),
      ("графік на 28 листопада\n1 черга: 08:00 - 10:00", 11, 28),
      ("графік на 31 грудня\n1 черга: 08:00 - 10:00", 12, 31),
    ]
    current_year = datetime.now().year

    for text, expected_month, expected_day in cases:
      with self.subTest(month = expected_month, day = expected_day):
        event = self.parser.parse(text)
        self.assertEqual(event.date, datetime(current_year, expected_month, expected_day))

  def test_intervals_before_first_group_are_ignored(self) -> None:
    # Time ranges in header text before any group appears should not attach to first group
    text = ("Оновлення станом на 06:00 - 07:00\n"
            "1.1 черга: 10:00 - 12:00")
    event = self.parser.parse(text)

    self.assertEqual(len(event.groups), 1)
    self.assertEqual(event.groups[0].group, "1.1")
    self.assertEqual(event.groups[0].total, timedelta(hours = 2))
    self.assertEqual(len(event.groups[0].times), 1)

  def test_group_without_trailing_intervals_is_not_emitted(self) -> None:
    # Groups with zero time intervals should not appear in resulting groups
    text = ("1.1 черга: 02:00 - 04:00\n"
            "2.1 черга:\n"
            "3.1 черга: 06:00 - 07:00")
    event = self.parser.parse(text)

    self.assertEqual([g.group for g in event.groups], ["1.1", "3.1"])
    self.assertEqual(event.total_outage, timedelta(hours = 3))

  def test_two_digit_groups_up_to_99_and_boundary_rejection(self) -> None:
    text = ("99.9 черга: 01:00 - 02:00\n"
            "99 черга: 03:00 - 04:00\n"
            "123.4 черга: 05:00 - 06:00\n"
            "123 черга: 07:00 - 08:00")
    event = self.parser.parse(text)
    group_ids = [g.group for g in event.groups]

    self.assertIn("99.9", group_ids)
    self.assertIn("99", group_ids)
    self.assertNotIn("123.4", group_ids)
    self.assertNotIn("123", group_ids)

  def test_time_formats_and_multiple_intervals_per_group(self) -> None:
    text = ("1.1 черга: 00:00 - 02:00, 7:00 - 08:30; 22:00 - 24:00\n"
            "2.1 черга:\n"
            "  09:00 - 10:15\n"
            "  18:00 - 19:45")
    event = self.parser.parse(text)
    by_group = {g.group: g for g in event.groups}

    self.assertEqual(len(by_group["1.1"].times), 3)
    self.assertEqual(by_group["1.1"].total, timedelta(hours = 5, minutes = 30))

    self.assertEqual(len(by_group["2.1"].times), 2)
    self.assertEqual(by_group["2.1"].total, timedelta(hours = 3))

  def test_group_with_word_marker_and_fractional_id(self) -> None:
    text = ("група 1.1: 01:00 - 02:00\n"
            "15.7 черга: 03:00 - 05:00")
    event = self.parser.parse(text)
    self.assertEqual([g.group for g in event.groups], ["1.1", "15.7"])
    self.assertEqual(event.groups[0].total, timedelta(hours = 1))
    self.assertEqual(event.groups[1].total, timedelta(hours = 2))

  def test_date_with_latin_i_and_single_digit_day(self) -> None:
    text = "графік на 5 сiчня\n1 черга: 12:00 - 14:00"
    event = self.parser.parse(text)
    self.assertEqual(event.date, datetime(datetime.now().year, 1, 5))

  def test_invalid_date_raises_value_error(self) -> None:
    with self.assertRaises(ValueError):
      self.parser.parse("32.13.2026\n1 черга: 01:00 - 02:00")

  def test_single_digit_hours_in_time_ranges(self) -> None:
    # Verify single-digit hours like 7:00 and 9:30 are parsed accurately
    text = ("1.1 черга: 7:00 - 9:30, 14:00 - 16:15\n"
            "2.1 черга: 8:00 - 8:45")
    event = self.parser.parse(text)
    by_group = {g.group: g for g in event.groups}

    self.assertEqual(by_group["1.1"].total, timedelta(hours = 4, minutes = 45))
    self.assertEqual(by_group["2.1"].total, timedelta(minutes = 45))
    self.assertEqual(event.total_outage, timedelta(hours = 5, minutes = 30))

  def test_mixed_delimiters_and_bullet_lines_in_one_group(self) -> None:
    text = ("📌 3.2 черга:\n"
            "• 01:00 - 02:30; 06:00 – 07:15\n"
            "• 12:00 — 13:45, 20:00 до 22:00")
    event = self.parser.parse(text)

    self.assertEqual(len(event.groups), 1)
    grp = event.groups[0]
    self.assertEqual(grp.group, "3.2")
    self.assertEqual(len(grp.times), 4)
    self.assertEqual(grp.total, timedelta(hours = 6, minutes = 30))

  def test_repeated_group_id_replaces_previous_active_group_block(self) -> None:
    # When a group appears again later in the text, it starts a fresh block
    text = ("1.1 черга: 02:00 - 04:00\n"
            "1.1 черга: 10:00 - 13:00")
    event = self.parser.parse(text)

    self.assertEqual(len(event.groups), 2)
    self.assertEqual(event.groups[0].group, "1.1")
    self.assertEqual(event.groups[0].total, timedelta(hours = 2))
    self.assertEqual(event.groups[1].group, "1.1")
    self.assertEqual(event.groups[1].total, timedelta(hours = 3))
    self.assertEqual(event.total_outage, timedelta(hours = 5))

  def test_short_and_zero_length_intervals(self) -> None:
    text = ("1.1 черга: 12:00 - 12:00\n"
            "2.1 черга: 12:00 - 12:15")
    event = self.parser.parse(text)
    by_group = {g.group: g for g in event.groups}

    self.assertEqual(by_group["1.1"].total, timedelta(0))
    self.assertEqual(by_group["2.1"].total, timedelta(minutes = 15))
    self.assertEqual(event.total_outage, timedelta(minutes = 15))

  def test_non_time_colons_do_not_break_time_pattern(self) -> None:
    text = ("Графік на 28 листопада: оновлено о 08:15\n"
            "1.1 черга: 09:00 - 11:00")
    event = self.parser.parse(text)

    self.assertEqual(len(event.groups), 1)
    self.assertEqual(event.groups[0].group, "1.1")
    self.assertEqual(len(event.groups[0].times), 1)
    self.assertEqual(event.groups[0].total, timedelta(hours = 2))

  def test_all_ukrainian_months_in_date_parsing(self) -> None:
    # Verify all twelve Ukrainian month names resolve to expected month numbers
    month_samples = [
      (1, "10 січня"),
      (2, "10 лютого"),
      (3, "10 березня"),
      (4, "10 квітня"),
      (5, "10 травня"),
      (6, "10 червня"),
      (7, "10 липня"),
      (8, "10 серпня"),
      (9, "10 вересня"),
      (10, "10 жовтня"),
      (11, "10 листопада"),
      (12, "10 грудня"),
    ]
    current_year = datetime.now().year

    for expected_month, date_phrase in month_samples:
      with self.subTest(month = expected_month, phrase = date_phrase):
        text = f"Графік відключень на {date_phrase}\n1.1 черга: 08:00 - 10:00"
        event = self.parser.parse(text)
        self.assertEqual(event.date, datetime(current_year, expected_month, 10))

  def test_hyphen_and_dot_numeric_dates(self) -> None:
    # Verify dash and dot separators for both YMD and DMY formats
    samples = [
      ("Дата: 2026-03-05\n1.1 черга: 01:00 - 02:00", datetime(2026, 3, 5)),
      ("Дата: 2026.03.05\n1.1 черга: 01:00 - 02:00", datetime(2026, 3, 5)),
      ("Дата: 05-03-2026\n1.1 черга: 01:00 - 02:00", datetime(2026, 3, 5)),
      ("Дата: 05.03.2026\n1.1 черга: 01:00 - 02:00", datetime(2026, 3, 5)),
    ]

    for text, expected_date in samples:
      with self.subTest(expected_date = expected_date):
        event = self.parser.parse(text)
        self.assertEqual(event.date, expected_date)

  def test_date_extracted_amidst_other_numbers_and_times(self) -> None:
    text = ("Увага! Зміни графіку на 27 листопада\n"
            "12.1 черга: 00:00 - 03:30, 14:00 - 18:00 (7.5 год)\n"
            "2.1 черга: 09:00 - 12:00 (3 год)")
    event = self.parser.parse(text)
    expected_date = datetime(datetime.now().year, 11, 27)

    self.assertEqual(event.date, expected_date)
    for grp in event.groups:
      for interval in grp.times:
        self.assertEqual(interval.start.date(), expected_date.date())

  def test_total_outage_matches_sum_of_group_totals(self) -> None:
    text = ("2026-11-28\n"
            "1.1 черга: 01:00 - 03:00; 10:00 - 11:30\n"
            "2.1 черга: 04:00 - 06:00\n"
            "3.1 черга: 20:00 - 24:00")
    event = self.parser.parse(text)
    summed_groups = sum((g.total for g in event.groups), timedelta(0))

    self.assertEqual(event.total_outage, summed_groups)
    for grp in event.groups:
      summed_intervals = sum((t.length for t in grp.times), timedelta(0))
      self.assertEqual(grp.total, summed_intervals)

  def test_total_outage_and_average_calculation(self) -> None:
    text = ("2026-11-28\n"
            "1.1 черга: 00:00 - 03:00; 12:00 - 15:00\n"
            "2.1 черга: 06:00 - 10:30\n"
            "3.1 черга: 18:00 - 22:00\n"
            "4.1 черга: 08:00 - 16:00")
    event = self.parser.parse(text)

    # Group totals: 6h + 4h30m + 4h + 8h = 22h30m
    self.assertEqual(event.total_outage, timedelta(hours = 22, minutes = 30))
    self.assertEqual(len(event.groups), 4)

    average_outage = event.total_outage / len(event.groups)
    self.assertEqual(average_outage, timedelta(hours = 5, minutes = 37, seconds = 30))

  def test_impossible_calendar_dates_raise_value_error(self) -> None:
    invalid_phrases = [
      "графік на 30 лютого\n1.1 черга: 08:00 - 10:00",
      "графік на 31 квітня\n1.1 черга: 08:00 - 10:00",
      "графік на 31 листопада\n1.1 черга: 08:00 - 10:00",
    ]

    for text in invalid_phrases:
      with self.subTest(text = text), self.assertRaises(ValueError):
        self.parser.parse(text)

  def test_standalone_numbers_and_out_of_range_groups_ignored(self) -> None:
    text = ("Увага: до 5 будинків, напруга 220 В, 100 будинків\n"
            "100 черга: 01:00 - 02:00\n"
            "100.1 черга: 03:00 - 04:00\n"
            "1.1 черга: 05:00 - 07:00")
    event = self.parser.parse(text)
    group_ids = [g.group for g in event.groups]

    self.assertEqual(group_ids, ["1.1"])
    self.assertNotIn("5", group_ids)
    self.assertNotIn("220", group_ids)
    self.assertNotIn("100", group_ids)
    self.assertNotIn("100.1", group_ids)
    self.assertEqual(event.total_outage, timedelta(hours = 2))

  def test_zero_group_if_present_in_text(self) -> None:
    text = ("0 черга: 01:00 - 02:00\n"
            "0.1 черга: 03:00 - 04:00")
    event = self.parser.parse(text)
    group_ids = [g.group for g in event.groups]

    # Current regex allows 0 and 0.1 unless explicitly filtered
    self.assertEqual(group_ids, ["0", "0.1"])
    self.assertEqual(event.total_outage, timedelta(hours = 2))

  def test_invalid_hour_and_minute_raise_value_error(self) -> None:
    invalid_time_texts = [
      "1.1 черга: 25:00 - 26:00",
      "1.1 черга: 12:60 - 13:00",
      "1.1 черга: 08:15 - 09:75",
    ]

    for text in invalid_time_texts:
      with self.subTest(text = text), self.assertRaises(ValueError):
        self.parser.parse(text)

  def test_malformed_time_strings_are_ignored(self) -> None:
    text = ("1.1 черга: 12: - 14:00, aa:bb - cc:dd\n"
            "2.1 черга: 09:00 - 11:00")
    event = self.parser.parse(text)
    by_group = {g.group: g for g in event.groups}

    self.assertNotIn("1.1", by_group)
    self.assertEqual(by_group["2.1"].total, timedelta(hours = 2))

  def test_end_before_start_produces_negative_timedelta(self) -> None:
    # Documents current behavior when end time precedes start time on the same day
    text = "1.1 черга: 18:00 - 14:00"
    event = self.parser.parse(text)

    self.assertEqual(len(event.groups), 1)
    self.assertEqual(event.groups[0].total, timedelta(hours = -4))
    self.assertEqual(event.total_outage, timedelta(hours = -4))

  def test_provider_empty_string(self) -> None:
    self.assertIsNone(self.parser.get_power_provider(""))

  def test_provider_resolution_order_and_fallback(self) -> None:
    # Assumes text passed to get_power_provider is lowercased as expected by implementation
    self.assertEqual(self.parser.get_power_provider("графік від цек на завтра"), "CEK")
    self.assertEqual(self.parser.get_power_provider("повідомлення цэк"), "CEK")
    self.assertEqual(self.parser.get_power_provider("інформація дтек"), "DTEK")
    self.assertEqual(self.parser.get_power_provider("згадка цек, а потім дтек"), "CEK")
    self.assertEqual(self.parser.get_power_provider("згадка дтек, а потім цек"), "DTEK")
    self.assertIsNone(self.parser.get_power_provider("звичайне повідомлення без оператора"))

if __name__ == "__main__":
  unittest.main(verbosity = 2)

from datetime import date

from rota_logic import (
    assign_weekly_roles,
    availability_for_week,
    build_roster,
    month_weeks,
    parse_leave_lines,
    working_dates_in_month,
)


def test_parse_leave_range_and_single_day():
    entries = chr(10).join([
        "Usha 24-11-2025:26-11-2025",
        "Mohnaa 28-11-2025",
    ])
    leave_map, warnings = parse_leave_lines(entries)
    assert not warnings
    assert len(leave_map["usha"]) == 3
    assert date(2025, 11, 28) in leave_map["mohnaa"]


def test_invalid_and_reversed_leave_ranges_are_reported():
    entries = chr(10).join([
        "Usha 31-11-2025",
        "Mohnaa 28-11-2025:25-11-2025",
    ])
    leave_map, warnings = parse_leave_lines(entries)
    assert leave_map == {}
    assert len(warnings) == 2


def test_weekday_mode_excludes_weekends():
    dates = working_dates_in_month(2026, 2, False)
    assert dates[0] == date(2026, 2, 2)
    assert all(day.weekday() < 5 for day in dates)


def test_partial_leave_makes_employee_ineligible_for_weekly_shift():
    leave_map = {"usha": {date(2026, 2, 3)}}
    assert availability_for_week("Usha", date(2026, 2, 2), 2026, 2, False, leave_map) == "partial"


def test_month_boundary_only_counts_in_month_working_dates():
    leave_map = {"usha": {date(2026, 1, 31)}}
    assert availability_for_week("Usha", date(2026, 1, 26), 2026, 2, True, leave_map) == "ok"


def test_weekly_roles_are_unique_and_respect_leave():
    members, weeks = ["A", "B", "C", "D"], [date(2026, 2, 2)]
    sequences = {
        "Morning": ["A", "B", "C"],
        "General": ["A", "B", "C"],
        "Night": ["A", "B", "C"],
    }
    leave_map = {"a": {date(2026, 2, 3)}}
    result = assign_weekly_roles(members, weeks, sequences, 2026, 2, False, leave_map)
    chosen = [value for value in result[weeks[0]].values() if value]
    assert len(chosen) == len(set(chosen))
    assert "A" not in chosen


def test_leave_overrides_any_roster_assignment():
    members = ["Priyam", "Usha", "Simran", "Sanskar"]
    dates = working_dates_in_month(2026, 2, False)
    weeks = month_weeks(2026, 2, False)
    leave_map = {
        "priyam": {date(2026, 2, 3)},
        "usha": {date(2026, 2, 4)},
    }
    sequences = {
        "Morning": ["Usha", "Simran"],
        "General": ["Simran", "Sanskar"],
        "Night": ["Sanskar", "Usha"],
    }
    assignments = assign_weekly_roles(
        members, weeks, sequences, 2026, 2, False, leave_map,
        excluded_members={"Priyam"},
    )
    roster = build_roster(members, dates, assignments, 2026, 2, False, leave_map)
    assert roster["Priyam"][date(2026, 2, 3)] == "Leave"
    assert roster["Usha"][date(2026, 2, 4)] == "Leave"

"""Framework-independent scheduling logic for RotaGenie."""
from calendar import monthrange
from datetime import date, datetime, timedelta
from typing import Iterable


def parse_sequence(value: str) -> list[str]:
    return [name.strip() for name in value.split(",") if name.strip()]


def parse_leave_lines(text: str) -> tuple[dict[str, set[date]], list[str]]:
    """Parse Employee dd-mm-yyyy or Employee dd-mm-yyyy:dd-mm-yyyy entries."""
    leave_map: dict[str, set[date]] = {}
    warnings: list[str] = []
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            name, date_range = line.rsplit(maxsplit=1)
            start_text, end_text = date_range.split(":", maxsplit=1) if ":" in date_range else (date_range, date_range)
            start = datetime.strptime(start_text, "%d-%m-%Y").date()
            end = datetime.strptime(end_text, "%d-%m-%Y").date()
            if end < start:
                raise ValueError("end date precedes start date")
            key = name.strip().casefold()
            leave_map.setdefault(key, set())
            current = start
            while current <= end:
                leave_map[key].add(current)
                current += timedelta(days=1)
        except (ValueError, TypeError):
            warnings.append(f"Line {line_number}: invalid leave entry {raw_line!r}. Expected Employee dd-mm-yyyy:dd-mm-yyyy.")
    return leave_map, warnings


def working_dates_in_month(year: int, month: int, seven_day_mode: bool) -> list[date]:
    first, last = date(year, month, 1), date(year, month, monthrange(year, month)[1])
    result, current = [], first
    while current <= last:
        if seven_day_mode or current.weekday() < 5:
            result.append(current)
        current += timedelta(days=1)
    return result


def month_weeks(year: int, month: int, seven_day_mode: bool) -> list[date]:
    starts = {day - timedelta(days=day.weekday()) for day in working_dates_in_month(year, month, seven_day_mode)}
    return sorted(starts)


def availability_for_week(person: str, week_start: date, year: int, month: int,
                          seven_day_mode: bool, leave_map: dict[str, set[date]]) -> str:
    first, last = date(year, month, 1), date(year, month, monthrange(year, month)[1])
    day_count = 7 if seven_day_mode else 5
    days = [week_start + timedelta(days=i) for i in range(day_count)
            if first <= week_start + timedelta(days=i) <= last]
    if not days:
        return "full_off"
    leave_days = leave_map.get(person.casefold(), set())
    count = sum(day in leave_days for day in days)
    if count == 0:
        return "ok"
    return "full_off" if count == len(days) else "partial"


def assign_weekly_roles(members: Iterable[str], weeks: list[date],
                         sequences: dict[str, list[str]], year: int, month: int,
                         seven_day_mode: bool, leave_map: dict[str, set[date]],
                         excluded_members: set[str] | None = None) -> dict[date, dict[str, str | None]]:
    member_lookup = {name.casefold(): name for name in members}
    excluded = {name.casefold() for name in (excluded_members or set())}
    assignments = {}
    for week_index, week_start in enumerate(weeks):
        used, weekly = set(), {}
        for role in ("Morning", "General", "Night"):
            sequence = sequences.get(role, [])
            chosen = None
            if sequence:
                start_index = week_index % len(sequence)
                for offset in range(len(sequence)):
                    key = sequence[(start_index + offset) % len(sequence)].casefold()
                    if key not in member_lookup or key in excluded or key in used:
                        continue
                    if availability_for_week(key, week_start, year, month, seven_day_mode, leave_map) != "ok":
                        continue
                    chosen = member_lookup[key]
                    used.add(key)
                    break
            weekly[role] = chosen
        assignments[week_start] = weekly
    return assignments


def build_roster(members: list[str], dates: list[date],
                 assignments: dict[date, dict[str, str | None]],
                 year: int, month: int, seven_day_mode: bool,
                 leave_map: dict[str, set[date]]) -> dict[str, dict[date, str]]:
    roster = {}
    for person in members:
        person_roster = {}
        for day in dates:
            if day in leave_map.get(person.casefold(), set()):
                person_roster[day] = "Leave"
                continue
            week_start = day - timedelta(days=day.weekday())
            weekly = assignments.get(week_start, {})
            role = next((role for role, assigned in weekly.items()
                         if assigned and assigned.casefold() == person.casefold()), None)
            if role and availability_for_week(person, week_start, year, month, seven_day_mode, leave_map) == "ok":
                person_roster[day] = role
            else:
                person_roster[day] = "UK"
        roster[person] = person_roster
    return roster

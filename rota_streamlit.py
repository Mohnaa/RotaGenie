from datetime import date
from calendar import month_name

import pandas as pd
import streamlit as st

from rota_logic import assign_weekly_roles, build_roster, month_weeks, parse_leave_lines, parse_sequence, working_dates_in_month

st.set_page_config(page_title="RotaGenie — Monthly Rota Generator", layout="wide")
st.title("RotaGenie")
st.caption("Monthly shift scheduling with editable rotations, leave handling and downloadable rosters.")

with st.sidebar:
    st.header("Team and month")
    team_input = st.text_area("Team members (comma separated)",
        value="Mohnaa, Vamsi, Usha, Simran, Priyam, Abhay, Sanskar", height=120)
    members = list(dict.fromkeys(name.strip() for name in team_input.split(",") if name.strip()))
    today = date.today()
    month = st.selectbox("Month", range(1, 13), index=today.month - 1,
                         format_func=lambda value: month_name[value])
    year = st.number_input("Year", min_value=2000, max_value=2100, value=today.year, step=1)
    st.divider()
    mode = st.radio("Working days", ("Monday–Friday", "Monday–Sunday"))
    seven_day_mode = mode == "Monday–Sunday"
    st.divider()
    st.header("Employee leave")
    st.caption("One entry per line: Employee dd-mm-yyyy:dd-mm-yyyy. Single-day leave: use one date.")
    leave_text = st.text_area("Leave entries",
        value="Usha 24-11-2025:28-11-2025\nMohnaa 28-11-2025", height=120)
    st.divider()
    st.header("Weekly rotation sequences")
    morning_text = st.text_input("Morning", "Usha,Simran,Sanskar,Mohnaa,Vamsi")
    general_text = st.text_input("General", "Simran,Sanskar,Mohnaa,Vamsi,Abhay")
    night_text = st.text_input("Night", "Sanskar,Mohnaa,Vamsi,Abhay,Usha")
    st.divider()
    include_excel = st.checkbox("Enable Excel download", value=True)

if not members:
    st.error("Add at least one team member to generate a roster.")
    st.stop()

leave_map, leave_warnings = parse_leave_lines(leave_text)
for warning in leave_warnings:
    st.warning(warning)
member_keys = {member.casefold() for member in members}
unknown_names = sorted(name for name in leave_map if name not in member_keys)
if unknown_names:
    st.warning("Leave entries reference employees not in the team: " + ", ".join(unknown_names))

sequences = {"Morning": parse_sequence(morning_text),
             "General": parse_sequence(general_text),
             "Night": parse_sequence(night_text)}
for role, sequence in sequences.items():
    if not sequence:
        st.warning(f"The {role} rotation is empty. That role will remain unassigned.")

dates = working_dates_in_month(int(year), month, seven_day_mode)
weeks = month_weeks(int(year), month, seven_day_mode)
assignments = assign_weekly_roles(
    members, weeks, sequences, int(year), month, seven_day_mode, leave_map,
    excluded_members={"Priyam"})
roster = build_roster(members, dates, assignments, int(year), month, seven_day_mode, leave_map)

labels = {day: f"{day.strftime('%a')}\n{day.day:02d}" for day in dates}
rows = []
for person in members:
    row = {"Employee": person}
    row.update({labels[day]: roster[person][day] for day in dates})
    rows.append(row)
roster_df = pd.DataFrame(rows)

st.subheader(f"{month_name[month]} {int(year)} roster")
st.caption(f"{len(members)} employees · {len(dates)} working dates · {mode}")
st.dataframe(roster_df, use_container_width=True, hide_index=True)

st.subheader("Weekly shift assignments")
mapping_rows = []
for index, week_start in enumerate(weeks, start=1):
    weekly = assignments[week_start]
    mapping_rows.append({
        "Week": f"Week {index} ({week_start:%d %b})",
        "Morning": weekly["Morning"] or "UNASSIGNED",
        "General": weekly["General"] or "UNASSIGNED",
        "Night": weekly["Night"] or "UNASSIGNED",
    })
mapping_df = pd.DataFrame(mapping_rows)
st.dataframe(mapping_df, use_container_width=True, hide_index=True)

st.download_button("Download CSV", roster_df.to_csv(index=False).encode("utf-8"),
    file_name=f"rotagenie_{int(year)}_{month:02d}.csv", mime="text/csv")

if include_excel:
    try:
        import io
        with io.BytesIO() as output:
            with pd.ExcelWriter(output, engine="openpyxl") as writer:
                roster_df.to_excel(writer, index=False, sheet_name="Roster")
                mapping_df.to_excel(writer, index=False, sheet_name="Weekly Assignments")
            excel_data = output.getvalue()
        st.download_button("Download Excel", excel_data,
            file_name=f"rotagenie_{int(year)}_{month:02d}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except ImportError:
        st.error("Excel export requires openpyxl. Install it with pip install openpyxl.")

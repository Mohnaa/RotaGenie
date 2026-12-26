# RotaGenie — Monthly Shift Roster Generator

RotaGenie is a Python and Streamlit application that generates monthly team rosters from employee lists, editable weekly shift rotations, working-day settings, and employee leave.

It is a deterministic, rule-based scheduling prototype. It follows configured rotation order, avoids assigning one employee to multiple weekly shift roles, and prevents employees with leave during a week from receiving a fixed weekly shift assignment for that week.

## Features

- Generate monthly rosters in Monday–Friday or Monday–Sunday mode.
- Configure team members and weekly Morning, General, and Night rotation sequences.
- Enter employee leave as a date or inclusive date range.
- Ensure leave takes precedence over every roster assignment on the affected date.
- Avoid assigning the same employee to multiple fixed shift roles in one week.
- Export rosters as CSV or Excel.
- Keep scheduling logic separate from the Streamlit UI for independent testing.

## Scheduling approach

1. Convert the selected month into working dates and Monday-based week groups.
2. Parse leave entries into per-employee date sets.
3. For each week, each role scans its configured rotation sequence, starting at the week index.
4. A candidate is eligible for a fixed weekly shift only if they are in the team, are not excluded from fixed shifts, have no leave on any in-month working date that week, and have not already received another fixed role that week.
5. Generate the roster per date. Leave is displayed as Leave; employees without a fixed role default to UK.

If no eligible employee is found for a role, the weekly mapping displays UNASSIGNED. The scheduler does not silently violate availability or uniqueness rules to fill that role.

## Project structure

    .
    ├── rota_streamlit.py
    ├── rota_logic.py
    ├── tests/
    │   └── test_rota_logic.py
    ├── requirements.txt
    └── README.md

## Requirements

- Python 3.10+
- pip

## Run locally

    git clone https://github.com/Mohnaa/RotaGenie.git
    cd RotaGenie
    python -m venv .venv

Activate the environment:

    # macOS / Linux
    source .venv/bin/activate

    # Windows PowerShell
    # .venv\Scripts\Activate.ps1

Install and run:

    python -m pip install --upgrade pip
    pip install -r requirements.txt
    streamlit run rota_streamlit.py

Streamlit prints a local URL (normally http://localhost:8501).

## Leave input format

One employee per line:

    Arya 21-12-2004:28-11-2025
    Mohnaa 08-02-2002

Date ranges are inclusive. Employee names may contain spaces. Invalid entries are reported in the application.

## Tests

The scheduling module has no Streamlit or pandas dependency. Run its unit tests with:

    pytest -q

## Assumptions and limitations

- Morning, General, and Night are weekly assignments, not day-by-day rotating shifts.
- Rotation sequences restart at their first entry for the first week shown in each selected month.
- Employees assigned to fixed shifts must be available for every in-month working date in that week. Partial leave makes them ineligible for a fixed role for that week.
- Employees without a fixed role default to UK on non-leave dates, matching the original application's policy.
- Priyam is excluded from fixed Morning, General, and Night selection and defaults to UK unless on leave.
- The scheduler does not currently optimise total shift fairness, rest periods, maximum consecutive working days, skills, or employee preferences.
- There is no persistent employee database, authentication, or multi-team management.

Confirm these assumptions with the team before using generated rosters operationally.

## Roadmap

- Add configurable constraints and employee preferences.
- Measure workload and shift distribution fairness across multiple months.
- Add rest-period and consecutive-shift constraints.
- Evaluate a solver-backed optimisation mode such as Google OR-Tools.
- Add sample data and visual screenshots.

## Author

Mohnaa Ghosh · https://github.com/Mohnaa

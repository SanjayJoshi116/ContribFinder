## Why

Judging is where the project stops. The two sheets of real developers from October hold 3 of 39 and 0 of 40 grades, and up to 60 issues and 80 projects are still to come (K-8, K-9). A spreadsheet with ten columns has to be opened, scrolled, saved as CSV and never sorted wrongly. Judging one row at a time, with a key press, in five minutes here and there, is a task a person can finish.

## What Changes

- A command `judge_sheet` goes through any judging sheet one row at a time, asks for 0, 1 or 2, and saves after each answer. It can be stopped and continued at any time.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-evaluation`: judging a sheet in the terminal.

## Impact

- Backend: one command and a small function in `services/evaluation/sheet.py`; `core/reports.py` shares its safe write for text. README "Judging real developers" and "Judging issues".
- API, database, frontend, GitHub requests, ranking: none. The spreadsheet keeps working.

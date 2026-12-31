## Why

Three issue rules wait for one blind sheet (K-9), and the sheet cannot answer the question it is written for. With 20 graded rows per side, "the mean is not lower" accepts two equal sides in about half the cases and a clearly worse one (0.2 of 2 points) in a quarter. The sheet spends 20 of its 60 rows on issues both sides chose, which decide nothing. It also counts an issue that was closed or assigned since the last generation as "only before", although no rule removed it. And `benchmark_sheet` overwrites a graded sheet without asking.

## What Changes

- The evaluation of a graded issue sheet prints how sure the difference is and one of three answers: better, worse, cannot tell.
- The sheet holds only issues that one side chose: up to 30 per side instead of 20.
- Projects whose issues changed since the stored list was made are left out, and the command says how many.
- `benchmark_sheet` refuses to overwrite an existing file, as `issue_sheet` does.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-evaluation`: blind issue sheet (rows, left out projects, answer), no overwriting of sheets.

## Impact

- Backend: `services/evaluation/issue_sheet.py`, `bootstrap.py`, the commands `issue_sheet` and `benchmark_sheet`. README "Judging issues".
- API, database, frontend, GitHub requests, ranking: none.
- Build it before the sheet of K-9 is written. Fixes EVL-11 and EVL-12.

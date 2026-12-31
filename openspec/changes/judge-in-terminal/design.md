## Context

Every sheet is a CSV written by `sheet_text`: guide lines with `#`, a header, rows with a `grade` and a `note` column. `graded_rows` reads them, whatever the other columns are. `npm run manage` passes the terminal through (`stdio: 'inherit'`).

## Goals / Non-Goals

**Goals:** one command for all sheets; no grade is ever lost.

**Non-Goals:** opening the browser, a page in the app, changing how grades are imported or evaluated.

## Decisions

**D1. The CSV stays the only state.** No second file and no progress record: a row is done when it has a grade. So the spreadsheet and the terminal can take turns.

**D2. Rows are asked in a random order fixed by the sheet's names.** Project sheets are alphabetical. Somebody who stops after 15 rows should have a random sample, not the letters A to F. The file keeps its row order.

**D3. Rows on which two configurations disagree do not come first.** It would save some grades, but the choice favors the configurations compared at that moment, and mixing in random rows to hide it needs explaining and testing. Reconsider when sheets are finished regularly.

**D4. Answers:** `0`, `1`, `2`, Enter to skip the row for now, `b` for the row before, `q` to stop. Anything else asks again. Notes stay a matter for the spreadsheet.

**D5. The whole file is written after each grade** through a temporary file that is swapped in, as `write_json` does. If the file is open in a spreadsheet that locks it, the command says so and keeps asking for the same row.

**D6. Text from GitHub is shown without control characters.** Titles and descriptions are written by strangers, and a terminal obeys escape sequences.

## Risks / Trade-offs

- [The sheet is edited elsewhere at the same time] → Before each write the file is compared with what was read; a difference ends the command with a message instead of overwriting.
- [Quick answers are careless] → The guide is shown at the start and the link with every row.

## MODIFIED Requirements

### Requirement: Blind issue sheet
A management command SHALL write a judging sheet (CSV) for one user that compares the issues stored with the user's current recommendations with the issues the running code would choose from the stored issue data. It SHALL draw up to 60 issues, evenly from those only stored and those only chosen now, a side with fewer leaving its rows to the other, in a random order fixed by a seed. Issues that both sides chose SHALL NOT be in the sheet. Each row SHALL hold the repository, issue number, title, link, an empty grade column and an empty note column, preceded by the technologies in the user's profile and a grading guide (0 would not start it, 1 could start it, 2 fits well). The sheet SHALL NOT show which side an issue came from; that SHALL be written to a separate key file.

Only differences made by the rules SHALL be compared: a project SHALL be left out when one of its stored recommended issues is no longer open, unlocked, unassigned and recent enough, or when any of its issues was analyzed after the recommendations were made. The command SHALL say how many projects it left out.

Given a graded sheet and its key, the command SHALL print the mean grade and the number of graded issues per side, the difference of the means with a 95% interval, and one answer: better, worse or cannot tell. It SHALL answer better or worse only when the interval lies entirely above or below 0 and both sides have at least 10 grades. The same grades SHALL always give the same figures. The command SHALL NOT change stored data and SHALL NOT call GitHub.

#### Scenario: Sheet written
- **WHEN** the stored issues of a user and those chosen now differ
- **THEN** the sheet holds issues of both sides without saying which is which, none that both chose, and the key file names the side of each

#### Scenario: Issue closed since
- **WHEN** a stored recommended issue was closed after the recommendations were made
- **THEN** no issue of its project is in the sheet, and the command says that one project was left out

#### Scenario: Clear difference
- **WHEN** 30 issues of "only before" are graded 2 and 30 of "only now" are graded 0
- **THEN** the answer is "worse"

#### Scenario: No clear difference
- **WHEN** the interval of the difference includes 0
- **THEN** the answer is "cannot tell", with both means and the interval

#### Scenario: Few grades
- **WHEN** one side has 9 grades
- **THEN** the answer is "cannot tell", whatever the grades are

#### Scenario: Nothing to compare
- **WHEN** no issue is left that only one side chose
- **THEN** the command says so and writes no sheet

#### Scenario: Invalid grade
- **WHEN** a graded sheet holds the grade 3
- **THEN** the command fails naming the row and prints no result

## ADDED Requirements

### Requirement: Judging sheets are never overwritten
A command that writes a judging sheet SHALL refuse a path where a file exists, naming it, and SHALL leave that file unchanged, because it may hold grades.

#### Scenario: Graded sheet kept
- **WHEN** the sheet of an exported developer is written to a path that holds a graded sheet
- **THEN** the command ends with an error naming the file, and the grades are unchanged

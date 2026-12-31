## ADDED Requirements

### Requirement: Judging a sheet in the terminal
A management command SHALL let a person grade any judging sheet the project writes, one row at a time. It SHALL show the grading guide once, and for each row without a grade its texts, its link and how many rows are left, and ask for 0, 1 or 2; the person SHALL be able to skip a row, go back to the previous one and stop. The order SHALL be random but the same on every run for the same sheet, and SHALL NOT change the order of the rows in the file.

Each grade SHALL be saved in the sheet before the next row is shown, and an interrupted write SHALL leave the previous file whole. All other content of the sheet SHALL stay as it was. When the file cannot be written, or was changed by something else since it was read, the command SHALL say so and SHALL NOT overwrite it. Control characters in the texts SHALL NOT reach the terminal. The command SHALL refuse to run without an interactive terminal, and a file that is not a judging sheet SHALL end it with an error naming the problem.

#### Scenario: Continue later
- **WHEN** a person grades 10 of 40 rows, stops and starts the command again
- **THEN** it says that 30 rows are left and asks only for those

#### Scenario: Wrong key
- **WHEN** the person answers 5
- **THEN** the same row is asked again and nothing is written

#### Scenario: Correct the previous row
- **WHEN** the person goes back after grading a row
- **THEN** that row is shown with its grade, and a new answer replaces it

#### Scenario: Sheet open elsewhere
- **WHEN** the file was changed by a spreadsheet after the command read it
- **THEN** the command ends with a message and the changes of the spreadsheet stay

#### Scenario: Used as before
- **WHEN** a sheet was graded in the terminal
- **THEN** importing or evaluating it gives the same result as for one graded in a spreadsheet

#### Scenario: Escape sequence in a title
- **WHEN** an issue title holds a terminal escape sequence
- **THEN** it is shown without the control characters

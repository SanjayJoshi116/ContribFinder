## ADDED Requirements

### Requirement: Blind issue sheet
A management command SHALL write a judging sheet (CSV) for one user that compares the issues stored with the user's current recommendations with the issues the running code would choose from the stored issue data. It SHALL draw up to 60 issues, evenly from those only stored, those only chosen now and those in both, in a random order fixed by a seed, one row each: repository, issue number, title, link, the technologies in the user's profile, an empty grade column and an empty note column, preceded by a grading guide (0 would not start it, 1 could start it, 2 fits well). The sheet SHALL NOT show which side an issue came from; that SHALL be written to a separate key file. Given a graded sheet and its key, the command SHALL print the mean grade and the number of graded issues per side. The command SHALL NOT change stored data and SHALL NOT call GitHub.

#### Scenario: Sheet written
- **WHEN** the stored issues of a user and those chosen now differ
- **THEN** the sheet holds issues of both sides without saying which is which, and the key file names the side of each

#### Scenario: Grades evaluated
- **WHEN** the owner runs the command with the graded sheet and its key
- **THEN** it prints the mean grade and the number of graded issues for "only before", "only now" and "both"

#### Scenario: Nothing to compare
- **WHEN** the stored issues and those chosen now are the same
- **THEN** the command says so and writes no sheet

#### Scenario: Invalid grade
- **WHEN** a graded sheet holds the grade 3
- **THEN** the command fails naming the row and prints no result

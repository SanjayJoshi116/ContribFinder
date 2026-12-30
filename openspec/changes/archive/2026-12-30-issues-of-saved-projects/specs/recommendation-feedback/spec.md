## ADDED Requirements

### Requirement: Issues of saved projects
An entry of `GET /api/v1/saved` with a current recommendation SHALL give the recommendation's number of relevant issues. An entry that is not recommended and has the cause that it matches the profile SHALL give its relevant issues that are still open, best first, each with number, title, contribution type and address on GitHub; any other entry SHALL give none. These issues SHALL be the ones the match of the saved project found, by the same rules and up to the same number as for a recommendation. The number of database queries SHALL NOT grow with the number of entries.

The saved-projects page SHALL link the number of a recommended project to the relevant issues on its project page, and SHALL list the issues of the others on request, each linked to GitHub. Without relevant issues the entry SHALL say nothing about issues.

#### Scenario: Recommended project
- **WHEN** a saved project is recommended with 3 relevant issues
- **THEN** its entry shows "3 relevant issues", which leads to the issues on the project page

#### Scenario: Matches but is not recommended
- **WHEN** a saved project is not among the candidates, matches the profile and has 2 relevant issues
- **THEN** after the next generation its entry offers these 2 issues with links to GitHub

#### Scenario: Issue closed since
- **WHEN** one of the 2 issues is closed and removed by a refresh
- **THEN** the entry lists the other one, without waiting for a generation

#### Scenario: Saved from a search
- **WHEN** the user saves a search result with 3 relevant issues
- **THEN** the saved entry lists the same issues at once

#### Scenario: Archived project
- **WHEN** a saved project was archived after a generation that had found relevant issues
- **THEN** its entry shows no issues

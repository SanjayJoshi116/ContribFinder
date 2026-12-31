## ADDED Requirements

### Requirement: Browser checks with difficult data
The checks that every page gets SHALL also run with projects whose names, descriptions, topics and issue titles are as long as GitHub allows, missing, or in a script other than Latin, including one written from right to left, and with users whose first sync failed, whose refresh waits for GitHub's limit, or for whom no project was found. For each of these states the test SHALL see the text that explains it. This data SHALL NOT appear in the lists of the users that other tests use.

#### Scenario: Longest possible name on a phone
- **WHEN** the dashboard, the project page and the saved projects show a project with the longest possible owner and name in a window of 375 px
- **THEN** none of these pages can be scrolled sideways

#### Scenario: Nothing found
- **WHEN** a user whose discovery found no project opens the dashboard
- **THEN** the page says so and passes the same checks as every page

#### Scenario: Waiting for GitHub
- **WHEN** a user's refresh waits for GitHub's limit
- **THEN** the dashboard shows the stored list and says until when the refresh waits

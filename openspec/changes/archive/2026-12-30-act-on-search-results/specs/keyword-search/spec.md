## MODIFIED Requirements

### Requirement: Keyword search status and results
The system SHALL provide `GET /api/v1/keyword-search` with the requesting user's latest search: its job, keyword, start time, the number of repositories analyzed, left out and not checked, whether GitHub answered only in part, and its results, best first. A result SHALL contain the repository facts shown for a recommendation, the match label, technologies with the matched ones marked, reasons, activity label, relevant issue count, whether the user has saved the repository, and its relevant issues that are still open, best first, each with number, title, contribution type and address on GitHub. It SHALL NOT contain a score. Repositories the user has dismissed since, and those whose name on GitHub now belongs to another repository, SHALL be left out; the number of those the user has dismissed SHALL be given. The number of database queries SHALL NOT grow with the number of results. Without a search, the job and keyword SHALL be null and the results empty. The endpoint SHALL use stored data only and SHALL return 401 when signed out.

#### Scenario: Completed search
- **WHEN** the user's search completed with 8 results
- **THEN** the response has the keyword, the COMPLETED job and 8 results in order, without a score

#### Scenario: Name taken by another project
- **WHEN** a result's repository was renamed on GitHub and another repository took its name since
- **THEN** the result is not returned

#### Scenario: Never searched
- **WHEN** a user who never searched requests it
- **THEN** the job and keyword are null and the results are empty

#### Scenario: Another user's search
- **WHEN** user A requests it and only user B has searched
- **THEN** nothing of user B's search is returned

#### Scenario: Issue closed since
- **WHEN** a result was found with 3 relevant issues and one was closed and removed by a refresh since
- **THEN** the result lists the other two

#### Scenario: Hidden since
- **WHEN** the user has dismissed 2 of 8 results
- **THEN** 6 results are returned, and the number of dismissed ones is 2

### Requirement: Search page
The SPA SHALL provide a search page at `/app/search`, linked from the dashboard, with a labelled keyword field and the latest search. While the job is active it SHALL show the current step, announce progress to assistive technology, disable starting another search and update without a reload. When finished it SHALL show the results as cards with match label, top reasons, technologies, activity, a link to GitHub, Save and Dismiss actions, and its relevant issues on request, each linked to GitHub, when the search ran, and how many analyzed projects were left out because they did not fit and how many could not be checked. When GitHub answered only in part it SHALL say, with or without results, that projects may be missing and to try again later, instead of suggesting another keyword. When the user has hidden results of the search, the page SHALL say how many, and SHALL NOT say that nothing matched when only hidden results are missing. It SHALL say that a search does not change the recommendations. A refused start or failed job SHALL be explained in words next to the form, including the clock time from which the next search is possible after a cooldown, and SHALL keep the typed keyword. No score or percentage SHALL be shown.

#### Scenario: Results
- **WHEN** a search for "parser" finishes with 8 results and 12 left out
- **THEN** the page shows 8 cards and says that 12 more projects were left out because they did not fit the profile

#### Scenario: No results
- **WHEN** a search finishes with no results
- **THEN** the page says that no project found for the keyword matches the profile and suggests another keyword

#### Scenario: Partial answer without results
- **WHEN** a search that GitHub answered only in part finishes with no results
- **THEN** the page says that projects may be missing and to try again later, and does not suggest another keyword

#### Scenario: Cooldown
- **WHEN** the start is refused with `search_cooldown` at 14:00 with 240 seconds left
- **THEN** the page says a new search is possible after 14:04 and the typed keyword stays in the field

#### Scenario: Returning during a search
- **WHEN** the user leaves the page during a search and comes back
- **THEN** the running search and its current step are shown

#### Scenario: Issues of a result
- **WHEN** the user opens "3 relevant issues" on a result
- **THEN** the three issues are listed with title and contribution type, each linking to GitHub

#### Scenario: Every result hidden
- **WHEN** a search found 2 matching projects and the user has hidden both
- **THEN** the page says that 2 projects were hidden, and does not suggest another keyword

#### Scenario: Checked project hidden
- **WHEN** a search for one project ended with `match` and the user then hides the project
- **THEN** the page says that they hid it and can restore it, not that it matches

### Requirement: Check one project
A search for one project SHALL look the project up by name, following a rename, instead of searching GitHub. A project SHALL be analyzed and ranked like the results of a keyword search only when it passes the repository rules of repository discovery; the star limits SHALL NOT apply. The search SHALL record one outcome:
- `match`: the project is the one result;
- `no_match`: it was analyzed and does not fit the profile;
- `not_found`: GitHub has no such public project;
- `own_repository`, `archived`, `fork`, `inactive`, `no_license` or `not_code`: the rule because of which it is never recommended;
- `dismissed`: the user has dismissed it;
- `unchecked`: it could not be analyzed now.

A project left out by a rule that its GitHub data already shows SHALL NOT be stored or analyzed. The project's name SHALL be treated like a keyword: never written to logs, also when its analysis fails, and replaced by the next search. The endpoint SHALL return the outcome, or null for a keyword search and while the job has not completed. When the user has restored a project whose stored outcome is `dismissed`, the endpoint SHALL return `restored` instead, also when the project was renamed since, and the page SHALL ask the user to search again.

#### Scenario: Project that fits
- **WHEN** a Python developer checks a Python project that shares their skills and has 8 stars
- **THEN** the outcome is `match`, and the one result has its match label and reasons

#### Scenario: Archived project
- **WHEN** the user checks an archived project
- **THEN** the outcome is `archived`, there is no result, and the project is not analyzed

#### Scenario: No longer archived
- **WHEN** the user checks a project that was stored as archived 2 hours ago and was unarchived since
- **THEN** the outcome is not `archived`, although its stored data is still fresh

#### Scenario: Unknown project
- **WHEN** GitHub answers the lookup with 404
- **THEN** the job is COMPLETED with the outcome `not_found`

#### Scenario: List found by the analysis
- **WHEN** the analysis shows that the project is a curated list
- **THEN** the outcome is `not_code` and there is no result

#### Scenario: Renamed project
- **WHEN** the user checks a project by its former name
- **THEN** the project is checked under its current name

#### Scenario: Below the minimum score
- **WHEN** the project was analyzed and its score is below the minimum
- **THEN** the outcome is `no_match`, and no score is shown

#### Scenario: Pool unchanged
- **WHEN** a checked project fits
- **THEN** it is neither added to the candidate pool nor to the recommendations

#### Scenario: Restored since
- **WHEN** a check ended with `dismissed` and the user then restores the project
- **THEN** the page says that they restored it and can search again, not that they hid it

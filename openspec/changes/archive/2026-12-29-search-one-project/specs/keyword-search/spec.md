## MODIFIED Requirements

### Requirement: Start a keyword search
The system SHALL let a signed-in user start a keyword search with `POST /api/v1/keyword-search`, CSRF-protected, and SHALL answer with HTTP 202 and the job without waiting for GitHub. The keyword SHALL have 2 to 100 characters and at most 5 words, each made of letters, digits and the characters `.`, `+`, `#`, `-` and `_` and containing at least one letter or digit. Instead of a keyword the user MAY give one project: `<owner>/<name>`, or an address on `github.com` whose path starts with it, which SHALL be reduced to `<owner>/<name>`; this input SHALL have at most 500 characters. Any other input SHALL be rejected with a 400 error. Starting a search SHALL replace the user's previous search and its results. A start SHALL be refused, changing nothing, with:
- 409 `github_not_connected` when no GitHub account is connected;
- 409 `not_analyzed` when the user has no analyzed developer profile;
- 409 `search_running` when a keyword search of the user is active;
- 409 `discovery_running` when a sync, profile analysis or discovery of the user is active;
- 429 `search_cooldown` with a `Retry-After` header when the user's previous search started less than the configured cooldown ago (default 5 minutes), whatever its outcome.

#### Scenario: Search started
- **WHEN** a user with an analyzed profile and no active job posts the keyword "parser"
- **THEN** the response is 202 with a PENDING job, and no GitHub call was made during the request

#### Scenario: Qualifier in the keyword
- **WHEN** the user posts the keyword "parser stars:>5"
- **THEN** the response is 400 and no job is created

#### Scenario: Search already running
- **WHEN** the user posts "compiler" while their search for "parser" is running
- **THEN** the response is 409 `search_running` and the search for "parser" continues

#### Scenario: Discovery running
- **WHEN** the user starts a search while their repository discovery is running
- **THEN** the response is 409 `discovery_running` and no job is created

#### Scenario: Too soon
- **WHEN** the user's previous search started 1 minute ago and failed, and the cooldown is 5 minutes
- **THEN** the response is 429 `search_cooldown` with a `Retry-After` of about 240 seconds, and the previous search is unchanged

#### Scenario: Project by name
- **WHEN** the user posts "encode/httpx"
- **THEN** the response is 202, and the search is for that one project

#### Scenario: Project by address
- **WHEN** the user posts "https://github.com/encode/httpx/issues?q=is:open"
- **THEN** the response is 202, and the search is for `encode/httpx`

#### Scenario: Address elsewhere
- **WHEN** the user posts "https://github.com.example.org/encode/httpx"
- **THEN** the response is 400 and no job is created

#### Scenario: Project and words mixed
- **WHEN** the user posts "encode/httpx client"
- **THEN** the response is 400 and no job is created

## ADDED Requirements

### Requirement: Check one project
A search for one project SHALL look the project up by name, following a rename, instead of searching GitHub. A project SHALL be analyzed and ranked like the results of a keyword search only when it passes the repository rules of repository discovery; the star limits SHALL NOT apply. The search SHALL record one outcome:
- `match`: the project is the one result;
- `no_match`: it was analyzed and does not fit the profile;
- `not_found`: GitHub has no such public project;
- `own_repository`, `archived`, `fork`, `inactive`, `no_license` or `not_code`: the rule because of which it is never recommended;
- `dismissed`: the user has dismissed it;
- `unchecked`: it could not be analyzed now.

A project left out by a rule that its GitHub data already shows SHALL NOT be stored or analyzed. The project's name SHALL be treated like a keyword: never written to logs, also when its analysis fails, and replaced by the next search. The endpoint SHALL return the outcome, or null for a keyword search and while the job has not completed.

#### Scenario: Project that fits
- **WHEN** a Python developer checks a Python project that shares their skills and has 8 stars
- **THEN** the outcome is `match`, and the one result has its match label and reasons

#### Scenario: Archived project
- **WHEN** the user checks an archived project
- **THEN** the outcome is `archived`, there is no result, and the project is not analyzed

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

### Requirement: One project on the search page
The search page SHALL say that the field also takes one project, and SHALL show the outcome of such a search in words: that the project matches, with its card, or why it is not recommended. A project that does not match SHALL be described as not matching the public profile, never as a bad project.

#### Scenario: No license
- **WHEN** the outcome of a check of `org/tool` is `no_license`
- **THEN** the page says that ContribFinder does not recommend `org/tool` because it has no license

#### Scenario: Not found
- **WHEN** the outcome is `not_found`
- **THEN** the page says that no public project with this name was found and to check the spelling

#### Scenario: Rejected input
- **WHEN** the start is refused because of the input
- **THEN** the message names both forms, a keyword and `owner/name`, and the typed text stays in the field

# keyword-search Specification

## Purpose
Lets a signed-in developer look for open-source projects on a subject of their choice, where the keyword selects the projects and the developer's profile decides which ones fit and in what order.
## Requirements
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

### Requirement: Finding repositories by keyword
A keyword search SHALL look for repositories matching every word of the keyword as plain text, never as a search operator or qualifier, in each configured star band: once restricted to the developer's strongest demonstrated languages (up to 3) when they have any, and once without a language. The results SHALL pass the same pre-filters as repository discovery, and repositories the user dismissed SHALL be left out. The first repositories that pass, taken in turn from the searches with the language-restricted ones first, SHALL be analyzed, up to the configured number per search (default 20). Repository data that is still fresh SHALL NOT be fetched again, but the repository rules SHALL be applied again to what GitHub just answered, so that a project is never left out for a reason that no longer holds. When GitHub answers a search only in part, the search SHALL record that projects may be missing. The keyword SHALL NOT be written to logs.

#### Scenario: Developer with languages
- **WHEN** a developer whose strongest languages are Python and Rust searches for "parser" with two star bands
- **THEN** four GitHub searches run, two of them restricted to Python and Rust

#### Scenario: Operator words
- **WHEN** the keyword is "not found"
- **THEN** GitHub is searched for the words "not" and "found", and nothing is excluded

#### Scenario: Analysis cap
- **WHEN** the searches return 80 repositories that pass the filters and the cap is 20
- **THEN** 20 repositories are analyzed

#### Scenario: Every search refused
- **WHEN** GitHub rejects every search of the job as invalid
- **THEN** the job ends as FAILED with error code `search_refused`, not as a search without results

#### Scenario: Partial answer
- **WHEN** GitHub's search times out and answers one of the searches with incomplete results
- **THEN** the job completes with what was found, and the search is recorded as incomplete

### Requirement: Profile decides the matches
The analyzed repositories SHALL be ranked by the same relevance rules, scoring configuration and minimum score as recommendations; the keyword SHALL NOT affect the order. A repository that is ineligible, could not be analyzed or does not match the profile SHALL NOT be a result, and the number of analyzed repositories left out because they do not match SHALL be recorded, separately from the number that could not be analyzed (unavailable on GitHub, or being analyzed by another job). A repository whose analysis was abandoned by a dead worker SHALL be analyzed again. Each result SHALL have a match label and reasons generated only from computed signals.

#### Scenario: Profile match first
- **WHEN** a Python developer's search finds a popular Java project and a smaller Python project that matches their skills
- **THEN** the Python project is a result with its reasons, and the Java project, which shares nothing with the profile, is counted as left out

#### Scenario: Not analyzed
- **WHEN** 3 of the 20 chosen repositories could not be analyzed and 12 of the others match
- **THEN** there are 12 results, 17 analyzed, 5 left out and 3 that could not be checked

#### Scenario: Nothing matches
- **WHEN** none of the 20 analyzed repositories matches the profile
- **THEN** the job is COMPLETED with no results and 20 left out

### Requirement: Recommendations unaffected
A keyword search SHALL NOT add or remove candidates in the developer's pool, and SHALL NOT create, remove or reorder recommendations itself.

#### Scenario: Pool unchanged
- **WHEN** a keyword search completes with 8 results that are not in the developer's pool
- **THEN** the candidate pool and the recommendations are the same as before the search

### Requirement: Keyword search job
A keyword search SHALL run as a tracked background job with the steps search, analysis and ranking, in that order, and the same statuses, retries, recovery and cancellation as other jobs. A retried job SHALL NOT repeat completed steps or analyze a repository it already finished. Results SHALL appear only when complete, never partially.

#### Scenario: Retried during analysis
- **WHEN** a job hits a rate limit after analyzing 8 of 20 repositories and is retried
- **THEN** it analyzes the other 12 without searching GitHub again

#### Scenario: Data deleted during a search
- **WHEN** the user deletes their GitHub data while a search is running
- **THEN** the job is cancelled and writes no results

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


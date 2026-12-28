# developer-profile Specification

## Purpose

Builds and serves the user's structured, evidence-backed developer profile (summary, skills, interests, languages and internal matching signals) from stored GitHub data. It also presents that profile in the UI without claiming to measure expertise.
## Requirements
### Requirement: Structured developer profile
Each user with a completed analysis SHALL have exactly one developer profile. It SHALL contain:
- a summary;
- skills with confidence and evidence;
- interests with evidence;
- a language breakdown;
- an experience level;
- a preferred project size and a preferred issue difficulty;
- the time of the analysis.

Raw GitHub data (including the raw README) SHALL remain stored separately from the profile, and the profile SHALL contain only conclusions derived from it.

#### Scenario: Profile after first analysis
- **WHEN** a user's first sync completes including analysis
- **THEN** the user has one developer profile with an analysis time, and their raw profile README is unchanged

#### Scenario: Re-analysis replaces conclusions
- **WHEN** the profile is analyzed again after a repository gained the topic `kubernetes`
- **THEN** the user still has one profile, its skills include Kubernetes, and no skill or interest from the previous analysis remains unless the current data still supports it

### Requirement: Summary from computed signals
The profile summary SHALL be generated from templates filled only with computed signals: top languages, highest-confidence skills and top interests. It SHALL NOT contain claims that no signal supports. When there are not enough signals, the summary SHALL say that too little public activity was found.

#### Scenario: Summary content
- **WHEN** the top languages are Python and TypeScript, the top frameworks Django and React, and the top interest developer tooling
- **THEN** the summary mentions those and nothing else about the developer's skills

#### Scenario: Sparse account
- **WHEN** the user has no owned non-fork repositories, no README and no contributions
- **THEN** the summary states that little public activity was found, and the profile has no skills

### Requirement: Language breakdown
The profile SHALL include the user's languages aggregated across their owned non-fork repositories. Each language SHALL have total bytes, a share of all bytes and the number of repositories using it, ordered by bytes.

#### Scenario: Aggregation
- **WHEN** repository A has Python 7000 and TypeScript 3000 bytes and repository B has Python 1000 bytes
- **THEN** the breakdown is Python 8000 bytes (share 0.73, 2 repositories) followed by TypeScript 3000 bytes (share 0.27, 1 repository)

### Requirement: Internal experience level
The system SHALL estimate an experience level of beginner, intermediate or experienced from several observable signals. The signals are account age, active owned non-fork repositories, merged external pull requests, distinct repositories contributed to and the number of well-evidenced skills; contributions to forked repositories SHALL NOT count. The thresholds are configurable. When fewer than two signals have data, the level SHALL be `unknown`; repository count alone SHALL never decide the level. The experience level is an internal matching signal and SHALL NOT be shown in the UI or returned by the profile API.

#### Scenario: Multiple signals
- **WHEN** an account is 6 years old, has 15 active repositories, 25 merged external pull requests to 6 repositories and 10 well-evidenced skills
- **THEN** the experience level is experienced

#### Scenario: Insufficient signals
- **WHEN** an account is 2 weeks old and has no repositories or contributions
- **THEN** the experience level is unknown

#### Scenario: Not exposed
- **WHEN** the user requests their profile
- **THEN** the response contains no experience level

### Requirement: Preferences default
The preferred project size SHALL default to `any` and the preferred issue difficulty SHALL default to `unknown` until the user can set them. Analysis SHALL NOT overwrite values that differ from those defaults.

#### Scenario: Defaults
- **WHEN** a profile is created by the first analysis
- **THEN** its preferred project size is `any` and its preferred issue difficulty is `unknown`

### Requirement: Analysis runs from stored data
Profile analysis SHALL read only data stored in ContribFinder and SHALL make no GitHub requests. It SHALL run as the final step of every sync and SHALL also be available as a standalone background job for all users or one user, which operators start when weights or the catalog change. Analysis SHALL be idempotent: the same stored data and configuration SHALL produce the same profile. If analysis fails, the previous profile SHALL remain unchanged and the failure SHALL be recorded on the job. When analyses of the same user overlap, an analysis that read its data before the stored profile was analyzed SHALL NOT overwrite that profile. It SHALL complete without changes. Analyses of different users that run at the same time SHALL NOT fail each other.

#### Scenario: No GitHub calls
- **WHEN** a standalone analysis job runs for a user
- **THEN** no GitHub request is made and the profile's analysis time is updated

#### Scenario: Failure keeps previous profile
- **WHEN** analysis fails part-way through
- **THEN** the previous skills, interests and summary are unchanged and the job records the failure with error code `analysis_failed`

#### Scenario: Refresh re-analyzes
- **WHEN** the user presses Refresh and the sync completes
- **THEN** the profile's analysis time is later than before and reflects the newly synced data

#### Scenario: Older snapshot does not win
- **WHEN** a standalone analysis reads the user's data, then a sync's analysis reads newer data and stores its profile, and then the standalone analysis tries to store its result
- **THEN** the stored profile is the sync's, and the standalone job completes without changing it

#### Scenario: Concurrent analyses of different users
- **WHEN** two users' analyses that detect overlapping skills and interests store their profiles at the same time
- **THEN** both complete and neither fails with `analysis_failed`

### Requirement: Profile API
The system SHALL provide the requesting user's profile, skills and interests from stored data only:
- `GET /api/v1/profile` returns the summary, language breakdown, preferences and analysis time. A user without an analyzed profile gets HTTP 404 with error code `not_analyzed`.
- `GET /api/v1/profile/skills` returns a paginated list ordered by confidence. Each skill has its name, category, confidence, evidence summary (counts per source, distinct supporting repositories, last observed date) and evidence records (source, supporting repository name and URL, detail, observed date). It can be filtered by category.
- `GET /api/v1/profile/interests` returns a paginated list ordered by strength, each interest with its evidence records.

These endpoints SHALL expose only the requesting user's data.

#### Scenario: Skills with evidence
- **WHEN** a signed-in user with an analyzed profile requests `GET /api/v1/profile/skills?category=framework`
- **THEN** only framework skills are returned, each with its evidence summary and evidence records

#### Scenario: Not analyzed
- **WHEN** a user whose profile has never been analyzed requests `GET /api/v1/profile`
- **THEN** the response is HTTP 404 with error code `not_analyzed`

#### Scenario: Isolation
- **WHEN** user A requests their skills
- **THEN** no skill or evidence of user B is returned

### Requirement: Profile page
The signed-in profile page SHALL show:
- the summary;
- skills grouped by category, each with a bar whose label describes its evidence (for example "8 repositories · dependencies · README") rather than a percentage or an expertise claim;
- each skill's evidence records on demand, with links to supporting repositories;
- interests with their evidence, each record with its source, supporting repository, detail and when it was observed, as for skills;
- a languages chart;
- the repository list, the last-synced time and Refresh.

The page SHALL NOT display numeric confidence values or the experience level. Every skill SHALL be shown under its category, whatever the category; a skill whose evidence names no repository and no other kind SHALL still have a non-empty label. A skill's full name SHALL be readable even when the bar truncates it. Expanded skills and interests SHALL stay expanded when the profile is refreshed by a new analysis and the skill or interest is still detected. Each list on the page SHALL have a distinct accessible name (for example "Language skills" and "Languages by code"). The languages chart SHALL show the top languages by bytes, ordered by bytes whatever order the API returns, and fold the rest into "Other" only when two or more languages are left over; a single leftover language SHALL be shown by name. Every share in the chart, "Other" included, SHALL be computed from bytes, so the shown rows always account for all of the user's code. A language with a nonzero share under 1% SHALL be shown as "<1%", never as "0%".

#### Scenario: Evidence label
- **WHEN** Python has evidence from 8 repositories including dependency and README evidence
- **THEN** its bar is labeled with those evidence facts and no percentage is shown

#### Scenario: Evidence detail
- **WHEN** the user expands the Django skill
- **THEN** the page lists each evidence record with its source and a link to the supporting repository

#### Scenario: Profile not yet analyzed
- **WHEN** the user has synced data but no analyzed profile
- **THEN** the page shows the synced repositories and a message that the profile is being prepared, instead of an error

#### Scenario: Many small languages
- **WHEN** the user has 8 large languages and 12 more that each hold 0.3% of their bytes
- **THEN** the chart shows the 8 languages plus "Other" at 4%

#### Scenario: Tiny language in the top rows
- **WHEN** one of the top languages holds 0.2% of the bytes
- **THEN** it is shown as "<1%"

#### Scenario: Nine languages
- **WHEN** the user has exactly 9 languages
- **THEN** the chart shows all 9 by name and no "Other" row

#### Scenario: Expanded skill survives a refresh
- **WHEN** the user has Django's evidence expanded and a re-analysis that still detects Django finishes
- **THEN** Django's evidence stays expanded with the new records

#### Scenario: Distinct list names
- **WHEN** a screen-reader user lists the page's lists
- **THEN** the language skills and the languages chart have different names

### Requirement: Repositories left out of the profile
A signed-in user SHALL be able to choose which of their own non-fork repositories count for their profile. All SHALL count until the user decides otherwise. A repository that is left out SHALL provide no evidence for skills or interests, and SHALL NOT count for the language breakdown, the summary, the experience level or the topics used for discovery searches. It SHALL stay in the user's repository list, marked as left out, and SHALL still never be recommended to them. The choice SHALL survive later syncs as long as the repository stays in the synced set, and SHALL be deleted with the user's GitHub data.

#### Scenario: Tutorial left out
- **WHEN** the only evidence for Angular is the user's repository `me/angular-course`, and the user leaves it out
- **THEN** after the new analysis Angular is not among their skills, and `me/angular-course` is still listed and marked

#### Scenario: Kept over a sync
- **WHEN** the user left out a repository and a later sync completes
- **THEN** the repository is still left out

#### Scenario: Counted again
- **WHEN** the user lets a left-out repository count again
- **THEN** after the new analysis its evidence is back, without a new sync

#### Scenario: Never a candidate
- **WHEN** discovery finds a repository of the user that they left out
- **THEN** it is not added to their pool

### Requirement: Saving the choice of repositories
The system SHALL accept the complete set of left-out repositories in one request (`PUT /api/v1/profile/repositories/excluded`, CSRF-protected) and SHALL store it completely or not at all. A set that contains a repository the user does not own, or a fork, SHALL be rejected with HTTP 400. A changed choice SHALL start one analysis from stored data in the background; when an analysis is already running, the choice SHALL still take effect without another request by the user. An unchanged choice SHALL start nothing.

#### Scenario: Several repositories at once
- **WHEN** the user leaves out 5 repositories and saves
- **THEN** one analysis runs and none of the 5 provides evidence afterwards

#### Scenario: Not the user's repository
- **WHEN** the set contains the id of another user's repository
- **THEN** the response is 400 and the stored choice is unchanged

#### Scenario: Saved during an analysis
- **WHEN** the user saves a choice while an analysis that has already read their data is running
- **THEN** the profile ends up reflecting the saved choice

#### Scenario: Same choice again
- **WHEN** the user saves the choice that is already stored
- **THEN** the response is successful and no job starts

### Requirement: Gaps of the last sync are shown
When the last completed sync did not read everything, the profile page SHALL say so next to the last-synced time in plain counts: repositories read out of the total, repositories that could not be read, and the parts that did not finish. It SHALL also say when GitHub returned only part of the contributions. It SHALL say that refreshing can complete unfinished parts. When nothing is missing, no such text SHALL be shown.

#### Scenario: Repository cap
- **WHEN** the last sync read 100 of 240 repositories and 2 of them could not be read completely
- **THEN** the page says that 100 of 240 repositories were read and that 2 could not be read

#### Scenario: Unfinished contributions
- **WHEN** the last sync skipped the contributions step because GitHub was limiting requests
- **THEN** the page says that contributions could not be read and that a refresh can add them

#### Scenario: Complete sync
- **WHEN** the last sync read everything
- **THEN** the page shows the last-synced time without a note

#### Scenario: Part of the contributions
- **WHEN** GitHub marked the contribution search of the last sync as incomplete
- **THEN** the page says that GitHub returned only part of the contributions and that a refresh can try again

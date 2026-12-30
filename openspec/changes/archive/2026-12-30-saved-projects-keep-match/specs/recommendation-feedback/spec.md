## MODIFIED Requirements

### Requirement: Saved projects
The system SHALL provide `GET /api/v1/saved` (paginated, most recently saved first) listing the user's saved repositories, each with the save time, the repository summary, its current activity label, and its current recommendation (id, match label and reasons) or none when it is not recommended. For a repository that is not recommended the entry SHALL also give one cause: that it matches the profile, that it does not match, the repository rule that currently excludes it (archived, fork, inactive, no license, not a code project, or unavailable on GitHub), or that the cause is unknown. A rule SHALL take precedence over the stored match. With the cause that it matches, the entry SHALL give the stored match label and reasons. `DELETE /api/v1/saved/{repository_id}` SHALL unsave a repository whether or not it is still recommended. The frontend SHALL offer a saved-projects page with these entries; an entry whose repository is not recommended SHALL say so together with its cause, SHALL show the match label and the first reason when it still matches, and SHALL NOT claim a cause that is unknown. It SHALL NOT show a score.

#### Scenario: Saved but no longer recommended
- **WHEN** a saved repository is not in the user's latest recommendations
- **THEN** it is still listed, with no current recommendation, and the page says that it is not in the current recommendations

#### Scenario: Still a match
- **WHEN** no search has found a saved project for 30 days, so that it left the candidates, and it matches the profile
- **THEN** its entry shows its match label and first reason and says that it matches but is not in the current recommendations

#### Scenario: Archived since
- **WHEN** a saved project was archived after the last generation, which had found it to match
- **THEN** its entry says that it is not recommended because it is archived, and shows no match label

#### Scenario: Cause unknown
- **WHEN** a saved project that is not recommended has not been compared with the profile yet
- **THEN** its entry says only that it is not in the current recommendations

## ADDED Requirements

### Requirement: Match of saved projects
Each completed generation of recommendations SHALL compare every saved repository of the user with the profile, whether or not it is a candidate, using the same signals, scoring configuration and minimum score, and SHALL store with the saved entry its match label and reasons, or that it does not match. A saved repository that cannot be ranked (excluded by a rule or not analyzed) SHALL be stored as not compared. Saved repositories that are not candidates SHALL NOT enter the recommendations, and the recommendations, their order and labels SHALL be the same as without them. A cancelled or failed generation SHALL change no saved entry. The stored label and reasons SHALL be deleted with the entry.

#### Scenario: Saved project outside the candidates
- **WHEN** a generation runs for a user with 40 candidates and one saved project that is not a candidate
- **THEN** the recommendations contain only candidates, and the saved entry has a match label and reasons

#### Scenario: Below the last recommendation
- **WHEN** a saved candidate ranks 60th and 50 projects are recommended
- **THEN** it is not recommended, and its saved entry has its match label and reasons

#### Scenario: Profile changed
- **WHEN** the user leaves out repositories, so that nothing in their profile matches a saved project any more
- **THEN** after the next generation its entry says that it does not match the current profile

#### Scenario: Cancelled generation
- **WHEN** a generation is cancelled before it stores its result
- **THEN** the saved entries keep their stored match

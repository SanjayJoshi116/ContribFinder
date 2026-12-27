## ADDED Requirements

### Requirement: Weekly check against the real GitHub API
CI SHALL check every week, and on demand, that the application's own GitHub client still reads GitHub's public answers: a few fixed public repositories SHALL give a value for every checked field, and GitHub SHALL list the application's API version as supported. A missing value or an unsupported version SHALL fail the run and name what is missing. When GitHub cannot be reached or limits requests, the run SHALL report that it could not check, distinguishable from a difference. The check SHALL only read public data, SHALL need no secret beyond the workflow's read-only token, SHALL NOT run for pull requests, and SHALL NOT be required for a merge.

#### Scenario: Field removed by GitHub
- **WHEN** GitHub stops sending a repository's topics
- **THEN** the weekly run fails and names the topics

#### Scenario: Version no longer supported
- **WHEN** GitHub's list of supported versions does not contain the application's version
- **THEN** the run fails and names both the version in use and the supported ones

#### Scenario: GitHub unavailable
- **WHEN** GitHub answers with 503 during the run
- **THEN** the run reports that it could not check, not that a field is missing

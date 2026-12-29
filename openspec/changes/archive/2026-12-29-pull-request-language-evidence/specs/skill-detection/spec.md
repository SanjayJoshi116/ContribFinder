## MODIFIED Requirements

### Requirement: Contribution evidence
The system SHALL record contribution evidence from repositories the user does not own:
- a merged pull request is `pull_request` evidence;
- a public push is `commit` evidence, also after GitHub stops listing it;
- merged pull requests to the same repository reaching a configured count (default 3) are one `repeated_contribution` evidence record.

These records SHALL be attributed only to the catalog languages of the contributed repository, under the same share rule as owned repositories.

A merged pull request SHALL be evidence for such a language only when it changed a file of that language, and the count for repeated contributions SHALL include only those pull requests. A kind of file that several languages use SHALL count for each of them. A pull request whose changed files are not known, or not known completely, SHALL count for every such language. When the changed files of all the user's pull requests to the repository are known, the evidence SHALL say that they changed files of that language.

Each catalog skill that a topic of the contributed repository maps to SHALL get one `contributed_topic` evidence record for that repository, whatever the number of contributions, naming the topic. A topic that maps to a programming language SHALL provide no evidence. `contributed_topic` evidence SHALL NOT count as the user's own repository anywhere.

Evidence SHALL name the contributed repository, and evidence from pushes SHALL NOT call them recent; the time of the latest one is given. Contributions to a forked repository SHALL provide no evidence. When contribution data is unavailable, analysis SHALL continue without it.

#### Scenario: Merged pull request
- **WHEN** the user has one merged pull request to `pallets/flask`, a Python repository, and it changed a `.py` file
- **THEN** the Python skill has pull request evidence naming `pallets/flask`

#### Scenario: Repeated contribution
- **WHEN** the user has 4 merged pull requests that changed `.go` files in the same Go repository and the threshold is 3
- **THEN** the Go skill has one repeated contribution evidence record for that repository, in addition to its pull request evidence

#### Scenario: Contribution to a fork
- **WHEN** the user's only contributions are pushes to a forked Rust repository they do not own
- **THEN** no skill or interest gets evidence from that repository

#### Scenario: Contribution data unavailable
- **WHEN** GitHub search returned no usable contribution data for the user
- **THEN** skills are detected from the other sources and analysis completes

#### Scenario: Old push
- **WHEN** the user's only link to a Go repository is 2 pushes from three months ago
- **THEN** the Go skill has commit evidence naming that repository, with the detail "2 pushes" and the date of the latest push

#### Scenario: Topic of a contributed project
- **WHEN** the user has 5 merged pull requests to a Python repository with the topic `fastapi`, and no other evidence for FastAPI
- **THEN** FastAPI has one `contributed_topic` evidence record naming that repository and the topic, no pull request or repeated contribution evidence, and with the default weights a confidence of 0.30

#### Scenario: Topic that names a language
- **WHEN** a contributed repository has the topic `sql`, and SQL is 1% of its bytes
- **THEN** the SQL skill gets no evidence from that repository

#### Scenario: Not the user's own repository
- **WHEN** the user's only evidence for FastAPI is the topic of a project they contributed to, and a FastAPI project is recommended
- **THEN** no reason says that FastAPI appears in the user's repositories

#### Scenario: Documentation fix
- **WHEN** the user's only merged pull request to a Rust repository changed only `README.md`
- **THEN** the Rust skill gets no evidence from that repository

#### Scenario: Some pull requests touch the language
- **WHEN** the user has 4 merged pull requests to a Go repository, all with known files, 2 of them changed `.go` files, and the threshold is 3
- **THEN** the Go skill has pull request evidence that says 2 merged pull requests changed Go files, and no repeated contribution evidence

#### Scenario: Files not known yet
- **WHEN** the user has 3 merged pull requests to a Rust repository, none of them has been read, and the threshold is 3
- **THEN** the Rust skill has pull request and repeated contribution evidence, and the evidence does not say which files changed

#### Scenario: Push to a project
- **WHEN** the user's only contributions to a Go repository are 2 pushes
- **THEN** the Go skill has commit evidence, whatever files the pushes changed

### Requirement: Contribution language measurement
A management command SHALL measure, for GitHub logins given by the operator, how well merged pull requests match the
languages they count for. For each login it SHALL read the public merged pull requests in repositories the login does
not own, the most recently updated first up to a limit, and the names of the files each one changed. It SHALL leave out
contributions to forks and to projects without a language that gives evidence. The languages a pull request is measured against SHALL be all languages of the
project that pass the share rule of contribution evidence, whether the pull request touched them or not.

Over all logins together the report SHALL give:
- the number of pull requests read, and of those left out because a repository or its file list could not be read completely;
- the pairs of project and language that get evidence, how many of them no pull request touched, and how many are unclear because one could not be read completely;
- the pull requests that touched no file in any language they count for;
- the number of logins whose pull requests were not all read because of the limit;
- the file extensions that belong to no known language, with the number of files.

A file SHALL belong to a language by its extension or its name; an extension used by several languages SHALL count
for each of them. A pull request whose file list is incomplete SHALL NOT count as one that did not touch a language.

The report SHALL contain no login, repository, pull request or file name. The command SHALL NOT change any stored
profile, repository or recommendation. A login without merged pull requests SHALL count as an account without any. When
GitHub limits the requests, refuses the token or cannot be reached, the command SHALL end with an error and give no
partial figures.

#### Scenario: Documentation fix
- **WHEN** the only merged pull request of a login in a Rust project changed `README.md`
- **THEN** the pair of that project and Rust is reported as not touched, and the pull request as one that touched none of its languages

#### Scenario: One of several touches it
- **WHEN** a login has three merged pull requests in a Rust project and one of them changed `src/lib.rs`
- **THEN** the pair of that project and Rust counts as touched, and two pull requests touched none of their languages

#### Scenario: Shared extension
- **WHEN** a pull request changed only a `.h` file in a project that counts for C and C++
- **THEN** both languages count as touched

#### Scenario: Very large pull request
- **WHEN** GitHub does not return every file of a pull request
- **THEN** the pull request is counted as left out, and the pairs it could have touched are not reported as not touched because of it

#### Scenario: Nothing identifies a person
- **WHEN** the report is printed or written as JSON
- **THEN** it contains no login, repository, pull request or file name

#### Scenario: Rate limit
- **WHEN** GitHub limits the requests before every login was read
- **THEN** the command ends with an error that says so and prints no figures

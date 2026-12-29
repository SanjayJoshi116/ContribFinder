# skill-detection Specification

## Purpose

Detects a developer's technical skills from their stored GitHub data. It records the evidence behind each skill and turns that evidence into a configurable confidence value, so the profile explains itself and a lone README mention never counts as much as sustained use.
## Requirements
### Requirement: Canonical skill catalog
The system SHALL detect skills only against a canonical skill catalog. Each skill has a stable identifier, a display name, one category (language, framework, library, database, cloud, devops or tool) and a set of aliases. Aliases, GitHub language names, repository topics and dependency names that refer to the same technology SHALL resolve to one skill. Terms that match no catalog entry SHALL NOT create skills.

#### Scenario: Aliases resolve to one skill
- **WHEN** a README mentions "Postgres", a repository has the topic `postgresql` and a manifest depends on `psycopg`
- **THEN** the developer has one PostgreSQL skill (category database) with three pieces of evidence

#### Scenario: Unknown term ignored
- **WHEN** a README skills section lists "FooBarFramework", which is not in the catalog
- **THEN** no skill is created for it

### Requirement: README skill evidence
The system SHALL extract skill evidence from the stored profile README by matching catalog aliases in skill- or technology-related sections (headings such as "Skills", "Tech Stack", "Tools", "Languages"), in badge images (for example shields.io `logo=` parameters and alt text) and in skill-icon image URLs. Aliases that are common English words or ambiguous (for example "Go", "Rust", "Spring", "Express") SHALL be matched only inside those sections, badges or icons, never in free text. A skill SHALL get at most one README evidence record however often it is mentioned. Content inside HTML comments SHALL provide no evidence (an unterminated comment hides the rest of the README, as GitHub renders it), and a line inside a fenced code block SHALL never be read as a heading (a fence closes only on a run of the same character, at least as long, with nothing after it). A heading's title SHALL keep a trailing `#` that is part of a word (as in "C#"). A missing README SHALL produce no README evidence and SHALL NOT fail analysis.

#### Scenario: Skills section
- **WHEN** the README contains "## Tech Stack" followed by "Python, Django, React, Docker"
- **THEN** Python, Django, React and Docker each have one README evidence record

#### Scenario: Badge
- **WHEN** the README contains a shields.io badge with `logo=postgresql`
- **THEN** PostgreSQL has README evidence

#### Scenario: Ambiguous word in free text
- **WHEN** the README's introduction says "I like to go hiking" and no section, badge or icon mentions Go
- **THEN** the Go skill gets no README evidence

#### Scenario: Commented-out section
- **WHEN** the README contains a "## Tech stack" section listing Go and Rust inside `<!-- … -->`
- **THEN** neither Go nor Rust gets README evidence

#### Scenario: Comment in a code block
- **WHEN** a "## Skills" section lists Python, then a fenced shell block containing `# setup`, then Go
- **THEN** the section is not split at `# setup`, and Python and Go both have README evidence from the "Skills" section

#### Scenario: Unusual letter case
- **WHEN** the README contains a word with a Unicode case variant such as "Kotlın" (dotless ı)
- **THEN** analysis completes; the text either matches its catalog phrase or matches nothing

#### Scenario: No README
- **WHEN** the user has no profile README
- **THEN** analysis completes and no skill has README evidence

### Requirement: Repository language evidence
For each non-fork repository the user owns, the system SHALL record language evidence for every catalog language that is the repository's primary language or makes up at least a configured share of its bytes (default 10%). Each such repository SHALL be one evidence record that names the repository. Forked repositories SHALL NOT provide evidence.

#### Scenario: Language across repositories
- **WHEN** Python is at least 10% of the bytes in 8 of the user's owned non-fork repositories
- **THEN** the Python skill has 8 language evidence records, each naming its repository

#### Scenario: Minor language ignored
- **WHEN** Shell is 2% of a repository's bytes and not its primary language
- **THEN** that repository provides no Shell evidence

#### Scenario: Fork ignored
- **WHEN** a forked repository is written entirely in Rust
- **THEN** it provides no Rust evidence

### Requirement: Repository topic evidence
The system SHALL record topic evidence for each catalog skill that a topic of an owned non-fork repository maps to, naming the repository and the topic.

#### Scenario: Topic maps to skill
- **WHEN** an owned repository has the topics `django` and `rest-api`
- **THEN** the Django skill has topic evidence naming that repository and the topic `django`

### Requirement: Dependency evidence
The system SHALL record dependency evidence for each catalog skill that a dependency of an owned non-fork repository maps to, naming the repository, the manifest with its path in the repository, and the dependency. The supported manifests are requirements.txt, pyproject.toml, package.json, go.mod, Cargo.toml, pom.xml, build.gradle and build.gradle.kts, at the root or in folders below it (`github-data-sync` "Dependency manifest ingestion"). A skill SHALL get at most one dependency evidence record per repository, from the manifest closest to the root. Dependencies that are commented out SHALL provide no evidence. A requirements.txt line naming a package by direct reference (`name @ URL`) SHALL count as that package. A manifest value of an unexpected type (for example a string where a list of dependencies is expected) SHALL provide no dependencies rather than being misread. A manifest that cannot be parsed SHALL be skipped without failing analysis.

#### Scenario: Python dependency
- **WHEN** an owned repository's pyproject.toml depends on `djangorestframework` and `celery`
- **THEN** Django REST Framework and Celery each have dependency evidence naming that repository and pyproject.toml

#### Scenario: Unparseable manifest
- **WHEN** a repository's package.json is not valid JSON
- **THEN** that manifest provides no evidence and analysis completes

#### Scenario: Commented-out dependency
- **WHEN** a pom.xml has a Spring Boot dependency only inside `<!-- … -->`, or a build.gradle has it only on a `//` line
- **THEN** Spring Boot gets no dependency evidence from that manifest

#### Scenario: Direct reference
- **WHEN** a requirements.txt contains `django @ https://example.com/django.whl`
- **THEN** Django has dependency evidence from that line

#### Scenario: Wrong value type
- **WHEN** a pyproject.toml declares `optional-dependencies = { dev = "pytest" }`
- **THEN** that group provides no dependencies (no single-letter names are stored)

#### Scenario: Manifest below the root
- **WHEN** an owned repository's only manifest is `apps/backend/pyproject.toml`, which depends on `django`
- **THEN** Django has dependency evidence naming that repository and `apps/backend/pyproject.toml`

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

### Requirement: Evidence records per skill
Every detected skill SHALL have at least one evidence record. Each record SHALL state its source (readme, language, topic, dependency, commit, pull_request, repeated_contribution or contributed_topic), the supporting repository when there is one, a short factual detail (such as the matched topic, dependency or byte share) and when it was observed. For each skill the system SHALL provide the number of evidence records per source, the number of distinct supporting repositories and the most recent observation date. Evidence text SHALL come only from the data it was computed from.

#### Scenario: Evidence summary
- **WHEN** Python has README evidence, 8 language evidence records and 2 dependency evidence records across 8 distinct repositories
- **THEN** the Python skill reports readme 1, language 8, dependency 2, 8 supporting repositories and the latest observation date among them

### Requirement: Configurable evidence weights
Each evidence source SHALL have a weight between 0 and 1, taken from configuration. The defaults are readme 0.20, topic 0.30, language 0.50, dependency 0.60, commit 0.80, pull_request 0.90, repeated_contribution 1.00 and contributed_topic 0.30. The system SHALL refuse to start if a configured weight is missing or outside 0–1. Each analyzed profile SHALL record the weights it was computed with.

#### Scenario: Invalid weight
- **WHEN** the configured language weight is 1.5
- **THEN** the startup checks report an error and the application does not start

#### Scenario: Weights recorded
- **WHEN** a profile is analyzed with the default weights
- **THEN** the profile records those weights

### Requirement: Confidence with diminishing returns
Each skill SHALL have a confidence between 0 and 1 (exclusive of 1), computed only from its evidence and the configured weights:
- more evidence SHALL never lower confidence;
- repeated evidence from the same source SHALL add progressively less;
- a skill whose only evidence is one README mention SHALL have confidence equal to the README weight.

The same evidence and weights SHALL always give the same confidence.

#### Scenario: README only
- **WHEN** a skill's only evidence is one README mention and the README weight is 0.20
- **THEN** its confidence is 0.20

#### Scenario: Sustained use outranks a mention
- **WHEN** skill A has only README evidence and skill B has language evidence in 5 repositories and dependency evidence in 2
- **THEN** skill B's confidence is higher than skill A's

#### Scenario: Diminishing returns
- **WHEN** a skill gains a 10th language evidence record
- **THEN** its confidence increases by less than it did when it gained its 2nd

#### Scenario: Weight change applies on re-analysis
- **WHEN** the README weight is changed to 0.10 and the profile is re-analyzed
- **THEN** a README-only skill's confidence becomes 0.10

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

### Requirement: HTTP clients and Model Context Protocol in the catalog
The skill catalog SHALL cover HTTPX, aiohttp and the Model Context Protocol, detected through their packages, topics and names like other skills. The bare word "mcp" in a README SHALL NOT be enough by itself where ambiguous names are not accepted.

#### Scenario: HTTP client as a dependency
- **WHEN** an owned repository's `pyproject.toml` lists `httpx`
- **THEN** HTTPX is among the user's skills with dependency evidence naming that repository

#### Scenario: MCP server project
- **WHEN** a candidate has the topic `mcp-server` and depends on `@modelcontextprotocol/sdk`
- **THEN** its technologies include the Model Context Protocol, from topic and dependency

#### Scenario: Plug-in package
- **WHEN** a repository depends on `pytest-httpx` but not on `httpx`
- **THEN** it gives no evidence for HTTPX

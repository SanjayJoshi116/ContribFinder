## MODIFIED Requirements

### Requirement: Label normalization
The system SHALL map each issue's raw labels to canonical label categories: `good_first_issue`, `help_wanted`, `documentation`, `bug`, `enhancement`, `refactoring`, `testing`, `frontend`, `backend`, `performance`, `security`, `infrastructure`, `design`. Matching SHALL be case-insensitive, SHALL treat spaces, hyphens and underscores alike, SHALL ignore a leading scope prefix such as `type:`, `kind/`, `area/` or a bracketed one such as `[Type]`, and SHALL use a maintained alias list (for example `docs` → `documentation`, `good-first-issue` and `beginner friendly` → `good_first_issue`, `feature` → `enhancement`, `needs contributor` and `open for contribution` → `help_wanted`, `ci` → `infrastructure`). A label without such a punctuated scope whose leading words are on a maintained list of scope words (for example `type`, `kind`, `area`, `category`, `skill`, `level`, and the single letters `c`, `e` and `t` that some projects use) SHALL have those words as its scope, so `type-bug` reads as `bug`, `E-easy` as `easy` and `skill-level-easy` as `easy`. A lone single letter SHALL be a scope only when the rest is a known category or difficulty, so `C-API`, `c extension` and `e-commerce` have no scope. A leading `.` SHALL be kept (`.NET`). Labels that match no category SHALL be kept as raw labels only. Raw labels SHALL always be kept as GitHub sent them.

#### Scenario: Prefixed and aliased labels
- **WHEN** an issue has the labels `Type: Bug`, `docs` and `good-first-issue`
- **THEN** its canonical labels are `bug`, `documentation` and `good_first_issue`, and its raw labels are unchanged

#### Scenario: Unknown label
- **WHEN** an issue has the label `needs-triage`
- **THEN** it has no canonical label for it and the raw label is kept

#### Scenario: Bracketed scope
- **WHEN** an issue has the labels `[Type] Bug` and `[Area] Docs`
- **THEN** its canonical labels are `bug` and `documentation`

#### Scenario: Hyphen scope
- **WHEN** an issue has the labels `type-bug`, `C-feature-request` and `kind-documentation`
- **THEN** its canonical labels are `bug`, `enhancement` and `documentation`

#### Scenario: Label that only looks scoped
- **WHEN** an issue has the labels `good first issue` and `help wanted`
- **THEN** its canonical labels are `good_first_issue` and `help_wanted`

#### Scenario: Other words for help wanted
- **WHEN** issues have the labels `needs contributor`, `open for contributions`, `OSS contribution wanted` and `contributor needed`
- **THEN** each has the canonical label `help_wanted`

#### Scenario: Waiting for a contributor
- **WHEN** an issue has the label `waiting for contributor`
- **THEN** it has no canonical label for it

### Requirement: Issue technologies
The system SHALL detect the technologies an issue mentions in its title, labels and body using the same skill catalog and alias rules as for developers and repositories, recording where each was found. Ambiguous words SHALL follow the catalog's existing context rules: never in the title or body, and in a label anywhere except a scope made of scope words (so `C-bug` and `C-feature-request` do not mean C, while `C`, `C-API`, `lang: go`, `Rust: async` and `React Hooks` mean C, C, Go, Rust and React). Unambiguous catalog phrases SHALL count anywhere in a label. HTML comments in the body SHALL be ignored, also when they contain `>` or are never closed. Fenced code blocks and version lines in the body SHALL be ignored too. A version line is a short line that states an installed version or asks for one: it holds a version number or the word "version", and at most three other words besides numbers, words for the environment (such as OS, browser or platform) and small words such as "with"; in Chinese, Japanese and Korean text each character counts as a word. A line whose only number is a whole number is a version line only when it names nothing but the program ("Node.js 20"). The number of a list item and an issue number (`#123`) are not version numbers. The title and the labels SHALL be read in full.

#### Scenario: Technology in the title
- **WHEN** an issue's title is "Support async views in Django 5"
- **THEN** Django is among its technologies, with the title as the source

#### Scenario: Scope word is not a technology
- **WHEN** an issue has the labels `C-bug` and `C-feature-request`
- **THEN** C is not among its technologies

#### Scenario: Ambiguous word as the whole label
- **WHEN** an issue has the labels `lang: go` and `React Hooks`
- **THEN** Go and React are among its technologies, with the labels as the source

#### Scenario: Technology inside a template comment
- **WHEN** an issue's body holds `<!-- e.g. Python >= 3.10, Node.js 20 -->` and then "The button does nothing"
- **THEN** neither Python nor Node.js is among its technologies

#### Scenario: Version line of a bug form
- **WHEN** an issue's body holds "### Node.js Version", "- Python version: 3.12" and then "The button does nothing"
- **THEN** neither Node.js nor Python is among its technologies

#### Scenario: Whole number in a short sentence
- **WHEN** an issue's body says "Fails on Node.js 20"
- **THEN** Node.js is among its technologies, with the body as the source

#### Scenario: Numbered steps
- **WHEN** an issue's body lists "1. Migrate to Django" and "2. Add PostgreSQL support"
- **THEN** Django and PostgreSQL are among its technologies, with the body as the source

#### Scenario: Pasted code
- **WHEN** an issue's body mentions NumPy only inside a fenced code block
- **THEN** NumPy is not among its technologies

#### Scenario: Version in a sentence
- **WHEN** an issue's body says "The benchmark suite no longer works on Python 3.14 because of a missing module"
- **THEN** Python is among its technologies, with the body as the source

#### Scenario: Version in the title
- **WHEN** an issue's title is "Python 3.15"
- **THEN** Python is among its technologies, with the title as the source

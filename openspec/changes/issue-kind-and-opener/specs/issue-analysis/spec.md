## MODIFIED Requirements

### Requirement: Contribution type
The system SHALL classify each issue as one of `code`, `documentation`, `testing`, `bug_fix`, `feature`, `devops`, `design` or `unknown`. Canonical labels SHALL decide first, in a fixed priority order; title keywords SHALL decide only when no label applies; words that ask for a feature (a leading tag such as `[Feature]`, `feat:`, `Feature request:` or `Enhancement:`, or a leading "Add", "Support", "Implement" or "Allow") SHALL decide only when no other title keyword applies; when neither applies the type SHALL be `unknown`. The classification SHALL record which label or keyword decided it.

#### Scenario: Label decides
- **WHEN** an issue has the canonical label `documentation`
- **THEN** its contribution type is `documentation` and the evidence names that label

#### Scenario: Keyword decides
- **WHEN** an issue has no categorized label and the title "Fix typo in README"
- **THEN** its contribution type is `documentation` and the evidence names the keyword

#### Scenario: No evidence
- **WHEN** an issue has no categorized label and no recognized keyword
- **THEN** its contribution type is `unknown`

#### Scenario: Feature tag
- **WHEN** an issue has no categorized label and the title "[💡 Feature]: Allow to pass options to tsx"
- **THEN** its contribution type is `feature` and the evidence names the word

#### Scenario: Verb at the start
- **WHEN** an issue has no categorized label and the title "Add --open to the CLI"
- **THEN** its contribution type is `feature`

#### Scenario: Another keyword decides first
- **WHEN** an issue has no categorized label and the title "Add tests for the parser"
- **THEN** its contribution type is `testing`

#### Scenario: Feature word inside the title
- **WHEN** an issue has no categorized label and the title "Login page does not support feature flags"
- **THEN** its contribution type is `unknown`

## MODIFIED Requirements

### Requirement: Difficulty estimate
The system SHALL estimate each issue's difficulty as `beginner`, `intermediate`, `advanced` or `unknown` from several signals: difficulty-indicating labels (for example `good_first_issue`, `easy`, `medium`, `hard`), description length (ignoring HTML comments, such as the hints an issue template leaves in the description, and fenced code blocks, such as pasted logs and stack traces), the number of technologies the issue mentions, its contribution type, and its comment count, with every threshold from configuration, including the number of technologies that votes intermediate and the number of agreeing signals a level needs (default two). A scoped label SHALL indicate a difficulty only when every word of its scope is a difficulty scope word (for example `difficulty:`, `level/`, `complexity:`, `E-`, `Skill Level:`); a label under another scope (for example `Priority: Medium`, `severity: trivial`) SHALL NOT vote. The number of technologies that votes intermediate SHALL be lower than the number that votes advanced, so both can vote. A level SHALL be assigned only when at least that many signals, and never fewer than two, point to it and no signal points to a different level; a label alone SHALL NOT decide difficulty. `beginner` SHALL in addition need a difficulty-indicating label or a documentation contribution type among the signals that point to it: a short description that mentions one technology SHALL NOT be enough. Otherwise the difficulty SHALL be `unknown`. The estimate SHALL store every signal it considered and which way each pointed.

#### Scenario: Beginner with support
- **WHEN** an issue is labeled `good first issue`, has a short description and mentions one technology
- **THEN** its difficulty is `beginner` and its evidence lists the label, the short description and the technology count

#### Scenario: Label alone
- **WHEN** an issue is labeled `good first issue` and no other signal points to any level
- **THEN** its difficulty is `unknown`

#### Scenario: Contradicting signals
- **WHEN** an issue is labeled `good first issue` but has a very long description and mentions four technologies
- **THEN** its difficulty is `unknown`

#### Scenario: Template hints not counted
- **WHEN** an issue's description is a two-line report inside an issue template whose HTML comments make it longer than the long-description threshold
- **THEN** the description-length signal measures the report without the comments and votes as a short description

#### Scenario: Priority label does not vote
- **WHEN** an issue is labeled `good first issue` and `Priority: Medium`, has a short description and mentions one technology
- **THEN** its difficulty is `beginner`, and the priority label casts no vote

#### Scenario: Difficulty scope votes
- **WHEN** an issue is labeled `E-easy`, has a short description and mentions one technology
- **THEN** its difficulty is `beginner`, with the label among the beginner votes

#### Scenario: Pasted traceback not counted
- **WHEN** an issue's description is one sentence followed by a fenced code block holding a 4,500-character stack trace, and the long-description threshold is 4,000
- **THEN** the description-length signal measures the sentence only and votes as a short description

#### Scenario: Equal technology thresholds refused
- **WHEN** the configuration sets the technology count that votes intermediate equal to the one that votes advanced
- **THEN** the startup checks report it as an error

#### Scenario: Short text with one technology
- **WHEN** an unlabeled bug report has a short description and mentions one technology
- **THEN** its difficulty is `unknown`, and its evidence still lists both signals as pointing to beginner

#### Scenario: Short documentation task
- **WHEN** an unlabeled issue titled "Fix typo in README" has a short description
- **THEN** its difficulty is `beginner`

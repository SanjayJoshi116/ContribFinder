## ADDED Requirements

### Requirement: Number of matching issues
Each recommendation SHALL store how many eligible issues were relevant for the developer before the best ones were kept, and the recommendation detail endpoint SHALL return it. When it is higher than the number of issues shown, the project page SHALL say so, for example "5 of 14 matching issues". Otherwise it SHALL say nothing.

#### Scenario: More than shown
- **WHEN** 14 issues of a project are relevant and five are kept
- **THEN** the page says "5 of 14 matching issues"

#### Scenario: All shown
- **WHEN** three issues are relevant and three are shown
- **THEN** the page shows no such line

#### Scenario: Generated before the number existed
- **WHEN** a recommendation was generated before the number was stored
- **THEN** the page shows no such line

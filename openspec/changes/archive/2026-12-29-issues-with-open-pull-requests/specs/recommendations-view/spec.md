## ADDED Requirements

### Requirement: Open pull request note in the relevant issues
Each relevant issue of the recommendation detail endpoint SHALL include the time the newest such pull request was last updated, or null when none was seen. The repository detail page SHALL show the same note as the issue detail page next to such an issue. The order and number of relevant issues SHALL NOT depend on it.

#### Scenario: One of three issues is mentioned
- **WHEN** a recommendation has three relevant issues and an open pull request mentions the first
- **THEN** the page shows the note at the first issue only, and the issues keep their order

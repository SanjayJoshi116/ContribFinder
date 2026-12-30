## ADDED Requirements

### Requirement: GitHub's issue type
The system SHALL store the name of the issue type GitHub returns with an issue, empty when the issue has none.

#### Scenario: Type stored
- **WHEN** GitHub returns an issue with the type "Epic"
- **THEN** the stored issue has the type "Epic"

#### Scenario: No type
- **WHEN** a repository does not use issue types
- **THEN** its issues are stored with an empty type

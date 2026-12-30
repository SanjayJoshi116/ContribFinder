## ADDED Requirements

### Requirement: Issues opened by the project
For each stored issue the system SHALL store whether GitHub names its author as an owner, member or collaborator of the repository. It SHALL NOT store who the author is.

#### Scenario: Member's issue
- **WHEN** GitHub returns an issue whose author is a member of the project
- **THEN** the issue is stored as opened by the project, without the author's name

#### Scenario: Outside author
- **WHEN** GitHub returns an issue whose author has contributed before but is not a member
- **THEN** the issue is not stored as opened by the project

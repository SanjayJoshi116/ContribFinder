## ADDED Requirements

### Requirement: Project's own issue on the issue page
The issue detail endpoint SHALL return whether the project opened the issue, and the issue page SHALL then say "Opened by the project". Otherwise the page SHALL say nothing about it, because GitHub does not show every membership. The fact SHALL NOT change an issue's score.

#### Scenario: Opened by the project
- **WHEN** the user opens a relevant issue that a member of the project opened
- **THEN** the page says "Opened by the project"

#### Scenario: Not known
- **WHEN** the user opens a relevant issue whose author is not shown as a member
- **THEN** the page says nothing about who opened it

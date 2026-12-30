## ADDED Requirements

### Requirement: Hidden issues in matching
The relevant issues shown for a project SHALL be the best ones the user has not hidden, up to the configured number, and the stated number of matching issues SHALL leave hidden ones out. The project's signals from issues, and so its score, order and match label, SHALL be the same as if no issue were hidden. Reasons about issues SHALL describe only issues that are shown; when none is shown there SHALL be no such reason.

#### Scenario: Rank unchanged
- **WHEN** a user hides issues of several projects and recommendations are generated again from the same data
- **THEN** every project has the same score, place and match label as before

#### Scenario: Reason matches the list
- **WHEN** a project has three relevant issues that mention the user's technologies and the user hides one
- **THEN** its reason speaks of two open issues, and two are listed

#### Scenario: All hidden
- **WHEN** the user hides every matching issue of a project
- **THEN** the project stays recommended at the same place, without issues and without a reason about issues

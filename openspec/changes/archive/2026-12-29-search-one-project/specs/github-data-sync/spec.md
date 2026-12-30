## ADDED Requirements

### Requirement: Private repositories refused
The system SHALL NOT store, analyze or show a repository that GitHub marks as private, whatever the user's token may read. In a list or a search result it SHALL be left out; when it is asked for by name or ID, the answer SHALL be the same as for a repository that does not exist. This holds for the user's own repositories, those they contributed to, search results and a project checked by name, because stored repositories are shared by all users.

#### Scenario: Private project checked by name
- **WHEN** a user checks a project by name and GitHub returns it marked as private
- **THEN** the outcome is `not_found`, and nothing about the project is stored

#### Scenario: Private repository of the user
- **WHEN** GitHub's list of the user's repositories holds one marked as private
- **THEN** the sync stores the others and leaves that one out

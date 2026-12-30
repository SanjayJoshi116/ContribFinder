## ADDED Requirements

### Requirement: Project facts on the issue page
The issue detail endpoint SHALL return the address of the repository's contributing guide, empty when none is known, and its setup facts. The issue page SHALL link the guide when an address is present and SHALL show the setup facts with the same words as the project page. It SHALL link to the project page also when it was opened from the list of issues.

#### Scenario: Guide and setup
- **WHEN** the user opens an issue of a project with a known contributing guide and a Dockerfile
- **THEN** the page links the guide and shows the container setup as found

#### Scenario: Nothing known
- **WHEN** the project has no known guide and was not analyzed for setup facts yet
- **THEN** the page shows no guide link and the setup facts as not available

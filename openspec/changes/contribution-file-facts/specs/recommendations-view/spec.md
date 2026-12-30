## ADDED Requirements

### Requirement: Link to the contributing guide
The recommendation detail endpoint SHALL return the stored address of the repository's contributing guide, empty when none is known. The repository detail page SHALL link the guide from the contribution guidelines when an address is present, and SHALL otherwise show the fact without a link.

#### Scenario: Guide linked
- **WHEN** a recommended repository has a contributing guide with a stored address
- **THEN** the contributing guide fact reads "Yes" with a link that opens the guide on GitHub

#### Scenario: Address not known yet
- **WHEN** a repository has a contributing guide but was last refreshed before addresses were stored
- **THEN** the fact reads "Yes" without a link

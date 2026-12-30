## ADDED Requirements

### Requirement: Contribution files found where projects keep them
A repository SHALL count as having issue templates when GitHub's community profile reports one, or when its `.github/ISSUE_TEMPLATE` directory holds a Markdown or YAML file other than the template chooser's configuration (`config.yml` or `config.yaml`). The directory SHALL be requested only when the community profile reports no template. When the request fails, the previously stored facts SHALL be kept as for any other failed part of an analysis.

The system SHALL store the address of the contributing guide that the community profile reports, only when it is an HTTPS address on `github.com`, and SHALL store none otherwise. It SHALL be refreshed together with the other community files.

#### Scenario: Templates in the directory
- **WHEN** the community profile reports no issue template and `.github/ISSUE_TEMPLATE` holds `bug.yml` and `config.yml`
- **THEN** the repository is stored as having issue templates

#### Scenario: Only a chooser configuration
- **WHEN** `.github/ISSUE_TEMPLATE` holds only `config.yml`
- **THEN** the repository is stored as having no issue templates

#### Scenario: No directory
- **WHEN** the community profile reports no issue template and the directory does not exist
- **THEN** the repository is stored as having no issue templates and the analysis succeeds

#### Scenario: Template already reported
- **WHEN** the community profile reports an issue template
- **THEN** the directory is not requested

#### Scenario: Guide removed
- **WHEN** a repository with a stored guide address is refreshed and the community profile no longer reports a guide
- **THEN** the stored address is empty

#### Scenario: Unexpected address
- **WHEN** the reported guide address is not an HTTPS address on `github.com`
- **THEN** no address is stored, and the repository still counts as having a guide

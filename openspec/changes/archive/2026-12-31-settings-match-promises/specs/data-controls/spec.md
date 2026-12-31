## ADDED Requirements

### Requirement: Stated periods follow the settings
The default session lifetimes and audit retention periods SHALL equal those stated on the privacy page. When a deployment configures another value for one of them, the configuration checks SHALL warn, naming the setting and the privacy page. The warning SHALL NOT block the start.

#### Scenario: Default changed without the page
- **WHEN** a developer changes the default of one of these periods, or the period on the page, but not both
- **THEN** the test suite fails

#### Scenario: Other period configured
- **WHEN** a process with production settings starts with `AUDIT_ADDRESS_RETENTION_DAYS=30`
- **THEN** it starts, and a warning says that the privacy page states 90 days

#### Scenario: Defaults
- **WHEN** no period is configured
- **THEN** no warning is given

## MODIFIED Requirements

### Requirement: Discovery status on the profile page
The profile page SHALL show a project discovery card with the discovery state: finding projects while a job is active and not waiting, why it waits and until when while it waits (`web-client` "Waiting jobs explained"), the number of eligible candidate projects and when discovery last completed, or a readable message when the last job failed. It SHALL update without a page reload while a job is active. It SHALL NOT show scores, match percentages or a ranked list.

#### Scenario: Discovery running
- **WHEN** the user's discovery job is RUNNING
- **THEN** the card says that projects are being found, and it changes to the completed state when the job completes, without a reload

#### Scenario: Discovery waiting
- **WHEN** the user's discovery job is RETRYING because GitHub limits requests until 14:05
- **THEN** the card says so with the time, and does not say that projects are being found

#### Scenario: Discovery completed
- **WHEN** the user's last discovery completed with 95 eligible candidates
- **THEN** the card shows 95 candidate projects and when discovery last completed

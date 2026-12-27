## ADDED Requirements

### Requirement: Gaps of the last sync are shown
When the last completed sync did not read everything, the profile page SHALL say so next to the last-synced time in plain counts: repositories read out of the total, repositories that could not be read, and the parts that did not finish. It SHALL say that refreshing can complete unfinished parts. When nothing is missing, no such text SHALL be shown.

#### Scenario: Repository cap
- **WHEN** the last sync read 100 of 240 repositories and 2 of them could not be read completely
- **THEN** the page says that 100 of 240 repositories were read and that 2 could not be read

#### Scenario: Unfinished contributions
- **WHEN** the last sync skipped the contributions step because GitHub was limiting requests
- **THEN** the page says that contributions could not be read and that a refresh can add them

#### Scenario: Complete sync
- **WHEN** the last sync read everything
- **THEN** the page shows the last-synced time without a note

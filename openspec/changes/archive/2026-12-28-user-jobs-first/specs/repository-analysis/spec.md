## ADDED Requirements

### Requirement: Background refreshes give way
A queued repository refresh SHALL start only when no user job (profile sync, profile analysis, discovery,
recommendation generation, keyword search) and no other background task is waiting in the queue, whatever
was queued first. This SHALL also hold for a refresh that is retried and for the refresh of a released
name. A refresh that already runs SHALL be left to finish. Refreshes SHALL still run in the order they were
queued among themselves, and which repositories are refreshed and when they are queued SHALL NOT change.

#### Scenario: Sync started behind a batch
- **WHEN** 50 refreshes are queued, all worker slots are busy with some of them, and a user starts a sync
- **THEN** the sync takes the next free slot, before the refreshes still waiting

#### Scenario: Retried refresh
- **WHEN** a refresh hits a rate limit and is queued again for a later time
- **THEN** it still gives way to user jobs then

#### Scenario: Nothing else waiting
- **WHEN** only refreshes are queued
- **THEN** they run at once, as many at a time as the worker has slots

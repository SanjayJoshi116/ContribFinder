## MODIFIED Requirements

### Requirement: Refresh rebuilds the pipeline
Refreshing (`POST /api/v1/profile/sync`, subject to the existing cooldown) SHALL run the whole pipeline as tracked background jobs: GitHub sync, profile analysis, repository discovery and recommendation generation, each starting when the previous one completes. A failed stage SHALL stop the chain and keep the previous results of later stages, except that a failed discovery SHALL be followed by a recommendation generation from the stored projects. The dashboard SHALL show which stage is running (syncing, analyzing, finding projects, preparing recommendations) and update without a reload.

#### Scenario: Full refresh
- **WHEN** a user refreshes and every stage succeeds
- **THEN** a sync, a discovery and a recommendation generation job complete in that order, and the dashboard shows each stage while it runs

#### Scenario: Discovery fails
- **WHEN** the discovery stage of a refresh fails
- **THEN** the projects stored before are ranked again, with the user's current profile and learning goals

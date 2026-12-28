## ADDED Requirements

### Requirement: Tab title during a refresh
On the dashboard and onboarding, while the tab is hidden, the tab title SHALL say that work is going on while a
job of the pipeline (sync, analysis, discovery, recommendations) is active and neither waiting nor stalled, and
that the results are ready once the pipeline has ended with a completed recommendation generation that started
after the last sync, analysis and discovery. Otherwise, and when the tab is visible, the title SHALL be the
application's usual one. It SHALL also return to that when the user leaves these pages.

To follow the pipeline, the status of an active job SHALL also be polled while the tab is hidden, at least 15
seconds apart. A status without an active job SHALL NOT be polled in a hidden tab. On returning to the tab the
statuses SHALL be read at once, as before.

#### Scenario: Ready in the background
- **WHEN** the user starts a refresh, switches to another tab, and sync, discovery and recommendations complete
- **THEN** the title says that work is going on and then that the results are ready, without a visit to the tab

#### Scenario: Back in the tab
- **WHEN** the title says that the results are ready and the user opens the tab
- **THEN** the title is the usual one again and the page shows the new results

#### Scenario: First run
- **WHEN** a new user leaves the tab on the onboarding page and the first run completes
- **THEN** the page moves on to the dashboard and the title says that the results are ready

#### Scenario: Refresh fails in the background
- **WHEN** the discovery fails while the tab is hidden
- **THEN** the title is the usual one and does not say that results are ready

#### Scenario: Tab stays visible
- **WHEN** the user watches the refresh
- **THEN** the title does not change

#### Scenario: Idle hidden tab
- **WHEN** the tab is hidden and no job is active
- **THEN** no status request is sent

## ADDED Requirements

### Requirement: Waiting jobs explained
While a job waits, the interface SHALL NOT describe it as progressing. For a RETRYING job it SHALL give
the reason, in the same words as for a failed job with that code, and the clock time of the next attempt
(with the date when it is another day). Without a known time, or once that time has passed, it SHALL say
that it tries again automatically. For a job with `waiting: true` it SHALL say that the job waits to
start. This SHALL hold on the dashboard, on onboarding, on the discovery card and on the search page.

A job that failed on a rate limit SHALL be shown with the clock time from which trying again makes sense
instead of "in a few minutes"; without a known time, or once it has passed, the general advice SHALL be
shown. A waiting job SHALL still count as unfinished: its status is polled, and Refresh stays disabled
while the sync waits.

#### Scenario: Rate limited on the dashboard
- **WHEN** the sync status returns a RETRYING job with `github_rate_limited` and `retry_at` 14:05
- **THEN** the dashboard says that GitHub is limiting requests and that it tries again at 14:05, not "Syncing GitHub data…"

#### Scenario: Rate limited during onboarding
- **WHEN** onboarding shows the same job
- **THEN** it gives the same reason and time

#### Scenario: Discovery retried
- **WHEN** the discovery status returns a RETRYING job with `github_unavailable` and a `retry_at`
- **THEN** the header and the discovery card say that GitHub is not responding and when it is tried again

#### Scenario: Time passed
- **WHEN** a RETRYING job's `retry_at` has passed and `waiting` is still false
- **THEN** the page says that it tries again automatically, without a time

#### Scenario: Not picked up
- **WHEN** the sync status returns a PENDING job with `waiting: true`
- **THEN** the dashboard and onboarding say that the job waits to start, and the page continues as usual once it runs

#### Scenario: Failed on a long limit
- **WHEN** the last sync failed with `github_rate_limited` and `retry_at` 14:40
- **THEN** the page advises to try again after 14:40

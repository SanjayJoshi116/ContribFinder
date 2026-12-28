## ADDED Requirements

### Requirement: Progress counts shown
When a running job has a progress, onboarding SHALL show it with the running step and the discovery card SHALL
show it with what is counted ("12 of 40 projects checked"). It SHALL be text, never a percentage. Without a
progress the pages SHALL look as before. A changed count SHALL NOT be announced by screen readers on every
poll. A stalled job SHALL NOT show a count as if it were moving.

#### Scenario: Onboarding
- **WHEN** onboarding shows a sync whose languages step runs with a progress of 12 out of 40
- **THEN** that step shows "In progress" and "12 of 40", and the other steps show no count

#### Scenario: Discovery card
- **WHEN** the discovery status returns a RUNNING job in its analysis step with a progress of 25 out of 60
- **THEN** the card says that projects are being found and that 25 of 60 projects are checked

#### Scenario: No progress known
- **WHEN** the running step has no progress
- **THEN** the page shows no count and no placeholder

#### Scenario: Screen reader
- **WHEN** the count changes from 25 to 26
- **THEN** the change is not announced, because the count is outside the live region

#### Scenario: Stalled sync
- **WHEN** a sync is stalled in its languages step
- **THEN** the step shows as stopped, without a count

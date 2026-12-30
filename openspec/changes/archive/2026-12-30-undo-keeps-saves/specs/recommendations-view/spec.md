## MODIFIED Requirements

### Requirement: New recommendations marked
List items and the detail of a recommendation SHALL carry `is_new`: true when the recommendation entered the
user's list at or after the start of their last completed sync, and a recommendation generation of the user had
already completed before that sync started. Otherwise it SHALL be false, also when it is not known when the
recommendation entered the list. A recommendation that stays in the list over later generations SHALL keep the
time it entered. A recommendation that left the list and comes back SHALL count as entering again,
except that a recommendation whose repository the user has hidden and restored SHALL NOT be marked as new.

The card and the detail page SHALL show a new recommendation with the word "New". The mark SHALL NOT change the
order of the recommendations or the match label.

#### Scenario: New after a refresh
- **WHEN** a user with recommendations refreshes, and the generation that follows adds two projects and keeps the others
- **THEN** the two have `is_new: true` and show "New", and the others do not

#### Scenario: First run
- **WHEN** a user's first sync, discovery and generation have completed
- **THEN** no recommendation is marked as new

#### Scenario: Added between two syncs
- **WHEN** a background generation adds a project a day after the last sync
- **THEN** the project is marked as new until the next sync completes

#### Scenario: Hidden and restored
- **WHEN** the user hides a project that has been in the list for weeks and chooses Undo
- **THEN** it comes back without the mark

#### Scenario: Next refresh
- **WHEN** the user refreshes again and a project marked as new stays in the list
- **THEN** it is no longer marked once that sync has completed

#### Scenario: From before this was recorded
- **WHEN** a recommendation was stored before the time was recorded
- **THEN** it is not marked as new

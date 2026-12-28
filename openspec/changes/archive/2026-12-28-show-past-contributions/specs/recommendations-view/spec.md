## ADDED Requirements

### Requirement: Past contributions shown
List items and the detail of a recommendation, and the entries of the saved list, SHALL carry `contributed`: true
when a merged pull request or a public push of the user to that repository is stored, otherwise false. Only the
user's own contributions SHALL count.

The recommendation card, the detail page and the saved list SHALL say in words that the user contributed to the
project before. They SHALL say nothing when `contributed` is false: contributions can be missing from the stored
data. The fact SHALL NOT change which projects are recommended, their order or their match label.

#### Scenario: Merged pull requests
- **WHEN** a recommended project has 4 stored merged pull requests of the user
- **THEN** its list item and its detail have `contributed: true`, and the card and the detail page say "You contributed here before"

#### Scenario: Pushes only
- **WHEN** the user's only stored contribution to a recommended project is a public push
- **THEN** `contributed` is true

#### Scenario: Saved project
- **WHEN** the user saved a project they contributed to, and it is no longer recommended
- **THEN** its entry in the saved list says that they contributed before

#### Scenario: No stored contribution
- **WHEN** nothing is stored about contributions of the user to a project, or what is stored counts neither a merged pull request nor a push
- **THEN** `contributed` is false and the pages say nothing about it

#### Scenario: Another user's contribution
- **WHEN** another user contributed to a project recommended to this user
- **THEN** `contributed` is false for this user

#### Scenario: Order unchanged
- **WHEN** a recommended project gets its first stored contribution and nothing else changes
- **THEN** its place in the list and its match label stay the same

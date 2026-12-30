## ADDED Requirements

### Requirement: Occasional contributors on the detail page
The activity signals of the recommendation detail endpoint SHALL include the count of occasional contributors with a merged pull request in 90 days, and whether the sample it comes from was cut off. The repository detail page SHALL show the count as a fact, with "at least" when the sample was cut off, and "Not available" when it is unknown. With a cut-off sample and a count of 0 the page SHALL say "None seen". It SHALL NOT describe the project as open or friendly, or its contributors as new.

#### Scenario: Cut-off sample
- **WHEN** the count is 7 and the sample was cut off
- **THEN** the fact reads "At least 7 people"

#### Scenario: Complete sample without any
- **WHEN** the count is 0 and the sample was complete
- **THEN** the fact reads "None"

#### Scenario: Older snapshot
- **WHEN** the latest snapshot was taken before the count existed
- **THEN** the fact reads "Not available"

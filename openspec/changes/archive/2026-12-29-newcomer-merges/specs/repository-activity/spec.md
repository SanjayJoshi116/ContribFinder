## ADDED Requirements

### Requirement: Occasional contributors with merged pull requests
With the activity signals, the system SHALL store how many different people had a pull request merged in the last 90 days, counting only people whom GitHub does not mark as owner, member or collaborator of the repository, who are not bots, and who have at most two merged pull requests in the same bounded sample. The count SHALL come from that sample without another request, and SHALL be unknown for snapshots taken before it existed. Names or accounts of the authors SHALL NOT be stored or logged. The count SHALL NOT be used by the activity label, eligibility, scoring or reasons.

#### Scenario: Counted people
- **WHEN** in the last 90 days two outside contributors had one pull request merged each, a third had five and a member had one
- **THEN** the count is 2

#### Scenario: Same person twice
- **WHEN** one outside contributor had two pull requests merged in the last 90 days and no other in the sample
- **THEN** the count is 1

#### Scenario: Bot
- **WHEN** the only merged pull request is from a bot account
- **THEN** the count is 0

#### Scenario: Deleted account
- **WHEN** a merged pull request has no author because the account was deleted
- **THEN** it is not counted and the analysis succeeds

#### Scenario: Never scored
- **WHEN** two otherwise identical candidates differ only in this count
- **THEN** they receive the same score, reasons and match label

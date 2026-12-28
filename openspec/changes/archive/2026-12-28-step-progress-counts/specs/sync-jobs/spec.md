## ADDED Requirements

### Requirement: Progress of the running step
Every job the API returns SHALL carry `progress`: the number of units done and the total of the step that is
running, or null. It SHALL be given for these steps of a RUNNING job, once the step knows its total and the
total is not zero:
- of a sync: languages and dependencies (repositories) and contributions (repositories contributed to);
- of a discovery: search (searches; a search that GitHub refused counts as done) and analysis (projects
  chosen for this run).

For every other step, status and job type it SHALL be null. The number done SHALL never exceed the total, and
a resumed step SHALL continue its count. Only the two numbers SHALL be exposed, never names, IDs or other
internal metadata.

#### Scenario: Languages being read
- **WHEN** a sync of 40 repositories has read the languages of 12
- **THEN** its job is returned with a progress of 12 done out of 40

#### Scenario: Discovery analyzing
- **WHEN** a discovery chose 60 projects to analyze and has finished 25
- **THEN** its job is returned with a progress of 25 done out of 60

#### Scenario: Refused search
- **WHEN** a discovery planned 20 searches, ran 7 and GitHub refused 1
- **THEN** the progress is 8 done out of 20

#### Scenario: Step without units
- **WHEN** a sync is reading the profile README
- **THEN** the progress is null

#### Scenario: Total not known yet
- **WHEN** the contributions step has started but has not yet found the repositories
- **THEN** the progress is null

#### Scenario: Resumed step
- **WHEN** a discovery is retried after analyzing 25 of 60 projects
- **THEN** its progress continues from 25 out of 60

#### Scenario: Finished job
- **WHEN** a job is COMPLETED or FAILED
- **THEN** its progress is null

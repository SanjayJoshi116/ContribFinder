## MODIFIED Requirements

### Requirement: Recommendation freshness
The system SHALL periodically (configured interval, default 30 minutes) start a generation job for every developer whose recommendations are older than their profile analysis, older than the latest analysis of a repository in their pool, or produced by a configuration that is no longer active; a developer whose last completed generation ran under a configuration that is no longer active SHALL be due even when it stored no recommendations. A repository being marked stale or picked up for a refresh SHALL NOT by itself make recommendations outdated; new data fetched for it (even if it was marked stale since), a completed refresh, a failure or any other analysis SHALL. When the developer's latest finished generation failed, the next one SHALL wait a configured delay (default 6 hours) after that failure unless the user or a pipeline step starts it; a failure followed by a completed generation SHALL NOT delay the sweep. A developer who has recommendations but no candidates left SHALL also get a generation job. It SHALL NOT start a job for a developer whose recommendations are current, or who has an active generation job. The run SHALL leave out developers whose user is deactivated, or whose last sign-in or session renewal is longer ago than the session lifetime, because they cannot open their recommendations. When such a user signs in, the system SHALL start a generation job at once if one is due by the same rules; signing in SHALL NOT wait for it or fail because of it. A job that cannot be queued for one developer SHALL NOT stop the run for the others.

#### Scenario: Repository refreshed
- **WHEN** the backlog refreshes a pooled repository after the developer's recommendations were generated
- **THEN** the next freshness run starts a generation job for that developer

#### Scenario: New configuration activated
- **WHEN** an operator activates configuration `v2`
- **THEN** the next freshness run regenerates the recommendations of every developer it covers under `v2`

#### Scenario: Nothing changed
- **WHEN** nothing relevant changed since the last generation
- **THEN** no job is started

#### Scenario: Marked stale only
- **WHEN** the staleness sweep marks a pooled repository stale and nothing else changed since the last generation
- **THEN** no job is started

#### Scenario: Analyzed, then marked stale before the sweep
- **WHEN** a pooled repository is analyzed after the last generation and marked stale before the next freshness run
- **THEN** that run starts a generation job

#### Scenario: Running generation left alone
- **WHEN** a developer is due and their generation job is running
- **THEN** the freshness run starts nothing and does not ask the running job to run again

#### Scenario: Failed generation backs off
- **WHEN** a developer's latest generation failed 10 minutes ago and they are otherwise due
- **THEN** the freshness run starts no job; after the configured delay it does

#### Scenario: Pool emptied
- **WHEN** a developer has recommendations and their candidate pool became empty
- **THEN** the next freshness run starts a generation job, which leaves them with no recommendations

#### Scenario: Failure followed by a success
- **WHEN** a developer's generation failed 30 minutes ago, a later generation completed 20 minutes ago, and their profile was re-analyzed 10 minutes ago
- **THEN** the next freshness run starts a generation job

#### Scenario: New configuration for a developer with no recommendations
- **WHEN** a developer's last completed generation under `v2` stored no recommendations and an operator activates `v3`
- **THEN** the next freshness run starts a generation job for that developer

#### Scenario: Queuing fails for one developer
- **WHEN** two developers are due and queuing the first one's job fails
- **THEN** the freshness run still starts the second one's job

#### Scenario: User away longer than a session lasts
- **WHEN** a developer is otherwise due and their last sign-in and last session renewal are older than the session lifetime
- **THEN** the freshness run starts no job for them

#### Scenario: Returning after a long time
- **WHEN** that developer signs in again
- **THEN** a generation job is started for them, and the sign-in redirect does not wait for it

#### Scenario: Returning with current recommendations
- **WHEN** a developer whose recommendations are current signs in
- **THEN** no generation job is started

#### Scenario: Deactivated user
- **WHEN** a developer is otherwise due and their user is deactivated
- **THEN** the freshness run starts no job for them

#### Scenario: Session renewed by use
- **WHEN** a developer signed in 20 days ago, their session was renewed yesterday, and they are otherwise due
- **THEN** the freshness run starts a generation job for them

## ADDED Requirements

### Requirement: Background work in the health answer
The health answer SHALL carry `background_work`, apart from the dependency checks:
- `ok`: the periodic job recovery ran within the last three of its intervals, which needs both a scheduler and a
  worker;
- `late`: its last run is longer ago;
- `unknown`: no run is recorded, or the record cannot be read;
- `not_configured`: background work runs inline, without a worker.

The value SHALL NOT change the overall status or the HTTP status code, so that a stopped worker does not take a
healthy web server out of service. It SHALL reveal no times, names or numbers. Failing to record a run SHALL NOT
make the job recovery fail, and reading the record SHALL NOT delay the answer further when Redis is not reachable.

#### Scenario: Worker and scheduler running
- **WHEN** the job recovery ran two minutes ago and its interval is five minutes
- **THEN** `background_work` is `ok`

#### Scenario: Worker stopped
- **WHEN** the last run was 20 minutes ago and the database and Redis are reachable
- **THEN** `background_work` is `late`, the overall status is `ok` and the response is HTTP 200

#### Scenario: Just deployed
- **WHEN** no run has been recorded yet
- **THEN** `background_work` is `unknown`

#### Scenario: Redis down
- **WHEN** Redis is not reachable
- **THEN** the response is HTTP 503 as before, `background_work` is `unknown`, and no second wait for Redis is added

#### Scenario: Without a worker
- **WHEN** no Redis URL is configured and tasks run inline
- **THEN** `background_work` is `not_configured`

#### Scenario: Run not recorded
- **WHEN** the job recovery cannot store the time of its run
- **THEN** it still requeues and fails jobs as usual, and the problem is logged

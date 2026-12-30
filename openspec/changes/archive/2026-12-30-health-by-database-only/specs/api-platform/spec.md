## MODIFIED Requirements

### Requirement: Health check
The system SHALL expose an unauthenticated health endpoint that reports whether the database and cache/queue are reachable, without revealing configuration or secrets. The HTTP status SHALL depend on the database only, since the application answers without the cache: an unreachable database SHALL give HTTP 503, an unreachable Redis HTTP 200 with the overall status `degraded`. The health endpoint SHALL NOT be rate limited and SHALL NOT be redirected to HTTPS, so infrastructure probes can call it at any rate over plain HTTP.

#### Scenario: All dependencies healthy
- **WHEN** a client requests `GET /api/v1/health/` and the database and Redis are reachable
- **THEN** the system responds with HTTP 200 and a body showing each dependency as `ok`

#### Scenario: Database down
- **WHEN** the database cannot be reached
- **THEN** the system responds with HTTP 503 and marks it as `unavailable`, with no connection strings or credentials

#### Scenario: Redis down
- **WHEN** Redis cannot be reached and the database can
- **THEN** the system responds with HTTP 200, the overall status `degraded` and Redis marked as `unavailable`, with no connection strings or credentials

#### Scenario: Redis not configured in local development
- **WHEN** no Redis URL is configured (local development without Redis) and the database is reachable
- **THEN** the system responds with HTTP 200 and reports Redis as `not_configured`

#### Scenario: Production requires Redis
- **WHEN** the application starts with production settings and no Redis URL
- **THEN** startup fails with a configuration error

#### Scenario: Frequent probes are not throttled
- **WHEN** one client address requests `GET /api/v1/health/` more often than the anonymous rate limit allows
- **THEN** every request gets the health response (200 or 503), never HTTP 429

#### Scenario: Plain-HTTP probe in production
- **WHEN** production settings enforce HTTPS and a probe requests `GET /api/v1/health/` over plain HTTP
- **THEN** the system answers the health check directly instead of redirecting to HTTPS

### Requirement: Background work in the health answer
The health answer SHALL carry `background_work`, apart from the dependency checks:
- `ok`: the periodic job recovery succeeded within the last three of its intervals, which needs both a scheduler and a
  worker, and no other periodic task is late;
- `late`: a periodic task last succeeded more than three of its own intervals ago; for one that never succeeded, the
  time counts from the first job recovery after which it was missing;
- `unknown`: no run of the job recovery is recorded, or the record cannot be read;
- `not_configured`: background work runs inline, without a worker.

The value SHALL NOT change the overall status or the HTTP status code, so that a stopped worker does not take a
healthy web server out of service. It SHALL reveal no times, names or numbers. Failing to record a run SHALL NOT
make the task fail, and reading the record SHALL NOT delay the answer further when Redis is not reachable. While a periodic task is late and the job recovery runs, the log SHALL name that task.

#### Scenario: Worker and scheduler running
- **WHEN** the job recovery succeeded two minutes ago, its interval is five minutes, and no other task is late
- **THEN** `background_work` is `ok`

#### Scenario: Worker stopped
- **WHEN** the last run was 20 minutes ago and the database and Redis are reachable
- **THEN** `background_work` is `late`, the overall status is `ok` and the response is HTTP 200

#### Scenario: Just deployed
- **WHEN** no run has been recorded yet
- **THEN** `background_work` is `unknown`

#### Scenario: Redis down
- **WHEN** Redis is not reachable
- **THEN** the response is HTTP 200 with the overall status `degraded`, `background_work` is `unknown`, and no second wait for Redis is added

#### Scenario: Without a worker
- **WHEN** no Redis URL is configured and tasks run inline
- **THEN** `background_work` is `not_configured`

#### Scenario: Run not recorded
- **WHEN** a periodic task cannot store the time of its run
- **THEN** it still does its work as usual, and the problem is logged

#### Scenario: One task keeps failing
- **WHEN** the daily deletion of old audit data has failed for four days while the job recovery runs every five minutes
- **THEN** `background_work` is `late`, the answer does not say which task, and the log names it

#### Scenario: Task that never succeeded
- **WHEN** a daily task has failed since the first deployment four days ago
- **THEN** `background_work` is `late`

#### Scenario: First day
- **WHEN** the app was deployed an hour ago and the daily tasks have not been due yet
- **THEN** `background_work` is `ok`

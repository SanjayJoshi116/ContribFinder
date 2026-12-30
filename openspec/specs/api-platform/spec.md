# api-platform Specification

## Purpose

Defines the shared API behaviour every ContribFinder capability relies on: a versioned base path, a machine-readable schema, health reporting, a single error format, and baseline protection (authentication, CSRF, throttling, security headers)
## Requirements
### Requirement: Versioned API base path
All application API endpoints SHALL be served under `/api/v1/`.

#### Scenario: Endpoint outside the base path
- **WHEN** a client requests an application endpoint without the `/api/v1/` prefix
- **THEN** the system responds with HTTP 404

### Requirement: OpenAPI schema
The system SHALL publish an OpenAPI 3 schema describing every `/api/v1/` endpoint, including request and response bodies and error responses. Frontend API types SHALL be generated from this schema.

#### Scenario: Schema is available
- **WHEN** a client requests `GET /api/v1/schema/`
- **THEN** the system returns a valid OpenAPI 3 document that includes the authentication and health endpoints

#### Scenario: Schema drift is detected
- **WHEN** the committed schema differs from the one generated from the backend code during CI
- **THEN** the CI run fails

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

### Requirement: Consistent error format
Every error response from `/api/v1/` SHALL use one JSON envelope with a stable machine-readable `code`, a human-readable `message`, and optional `details` (for example field-level validation errors). This SHALL also hold for errors raised by the web framework before a view runs, such as a disallowed host or an oversized request body. The answer to an unexpected error SHALL carry a short random number in `details.error_id`, and the log entry with the traceback SHALL carry the same number; the number SHALL reveal nothing about the user, the request or the cause.

#### Scenario: Validation error
- **WHEN** a request fails input validation
- **THEN** the system responds with HTTP 400 and a body of the form `{"error": {"code": "validation_error", "message": ..., "details": {...}}}`

#### Scenario: Unauthenticated request
- **WHEN** an unauthenticated client calls an endpoint that requires authentication
- **THEN** the system responds with HTTP 401 and `error.code` equal to `not_authenticated`

#### Scenario: Unexpected server error
- **WHEN** an unhandled exception occurs
- **THEN** the system responds with HTTP 500 and `error.code` equal to `server_error`, with no stack trace or internal detail in the body beyond the error number

#### Scenario: Framework-level bad request
- **WHEN** a request is rejected before reaching a view (for example an unexpected `Host` header or a body larger than the configured limit) and debug mode is off
- **THEN** the system responds with HTTP 400, a JSON body with `error.code` equal to `bad_request`, and no internal detail

#### Scenario: Framework-level permission denied
- **WHEN** a permission error is raised outside the API layer and debug mode is off
- **THEN** the system responds with HTTP 403, a JSON body with `error.code` equal to `permission_denied`

#### Scenario: Error found in the log
- **WHEN** an unhandled exception occurs in an API view, or outside of one while debug mode is off
- **THEN** exactly the number in `details.error_id` leads to a log entry with the traceback, and a second error has another number

#### Scenario: Expected error
- **WHEN** a request is refused with a 4xx status
- **THEN** the answer carries no error number

### Requirement: Authenticated by default
API endpoints SHALL require an authenticated session unless explicitly marked public. The only public endpoints in this change are health, schema, and GitHub sign-in start/callback.

#### Scenario: Protected endpoint without session
- **WHEN** a request without a session hits any endpoint not marked public
- **THEN** the system responds with HTTP 401

### Requirement: CSRF protection for state-changing requests
State-changing requests (POST, PUT, PATCH, DELETE) made with a session cookie SHALL require a valid CSRF token. The system SHALL provide a way for the frontend to get one.

#### Scenario: Missing CSRF token
- **WHEN** a signed-in client sends a POST without a valid CSRF token
- **THEN** the system rejects the request with HTTP 403 and `error.code` equal to `csrf_failed`

#### Scenario: Obtaining a CSRF token
- **WHEN** the frontend requests `GET /api/v1/auth/csrf/`
- **THEN** the system sets the CSRF cookie so later state-changing requests can include the token

### Requirement: Request throttling
The system SHALL limit request rates per user (authenticated) and per client address (anonymous), with stricter limits on sign-in endpoints. Limits SHALL be configurable. The client address SHALL be the address of the connecting peer unless the deployment declares how many trusted proxies sit in front of the application; only then SHALL the system take the client address from the forwarded-for header, counting from the right by that number of proxies. Values a client puts in forwarded headers SHALL NOT let it choose its own throttle identity.

#### Scenario: Throttle exceeded
- **WHEN** a client exceeds the configured rate for an endpoint
- **THEN** the system responds with HTTP 429, `error.code` equal to `throttled`, and a `Retry-After` header

#### Scenario: Spoofed forwarded header without a trusted proxy
- **WHEN** no trusted proxies are configured and an anonymous client sends each request with a different `X-Forwarded-For` value
- **THEN** all its requests count against one limit for its connecting address, and requests over the limit get HTTP 429

#### Scenario: Behind a trusted proxy
- **WHEN** one trusted proxy is configured and the proxy appends the real client address to `X-Forwarded-For`
- **THEN** the system throttles by that appended address, and a value the client prepended to the header has no effect

### Requirement: Cross-origin and security headers
The system SHALL only accept credentialed cross-origin requests from configured frontend origins. It SHALL send security headers that prevent MIME sniffing and framing and set a strict referrer policy. In production it SHALL enforce HTTPS with HSTS. The HSTS `includeSubDomains` and `preload` directives SHALL be sent only when the deployment enables them. The system SHALL treat a request as HTTPS based on a forwarded-protocol header only when trusted proxies are configured.

#### Scenario: Unknown origin
- **WHEN** a credentialed cross-origin request comes from an origin not in the allowed list
- **THEN** the response carries no CORS headers that permit it

#### Scenario: Security headers present
- **WHEN** any API response is returned
- **THEN** it includes `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` and `Referrer-Policy: same-origin`

#### Scenario: HSTS defaults in production
- **WHEN** production settings are used and the HSTS subdomain and preload options are not enabled
- **THEN** HTTPS responses carry `Strict-Transport-Security` with the configured `max-age` and without `includeSubDomains` or `preload`

#### Scenario: Forwarded protocol from an untrusted client
- **WHEN** no trusted proxies are configured and a client sends `X-Forwarded-Proto: https` over plain HTTP
- **THEN** the request is not treated as secure

### Requirement: Content Security Policy
The system SHALL send a `Content-Security-Policy` header on every response it serves that does not already carry one. A JSON response SHALL get a policy that allows loading nothing and forbids framing, `<base>` and form submission (`default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'`). Any other response (the admin, error pages) SHALL get a policy that allows resources only from the same origin, forbids framing, plugins and `<base>`, and allows form submission only to the same origin. Both policies SHALL be configurable; production startup SHALL refuse an empty policy.

#### Scenario: API response
- **WHEN** any API endpoint returns JSON, including an error
- **THEN** the response carries `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'`

#### Scenario: Admin page
- **WHEN** a staff user opens an admin page
- **THEN** the response carries the HTML policy, which includes `default-src 'self'` and `frame-ancestors 'none'`, and the page's own scripts and styles load

#### Scenario: Response that sets its own policy
- **WHEN** a view sets a `Content-Security-Policy` header itself
- **THEN** that header is sent unchanged

#### Scenario: Empty policy in production
- **WHEN** production settings set either policy to an empty string
- **THEN** startup fails with a configuration error naming the setting

### Requirement: Configuration validated at startup
Every process that serves requests or runs background jobs with production settings SHALL validate the application configuration before it starts work, and SHALL refuse to start when validation reports an error (for example missing token encryption keys or invalid evidence weights). A check the operator has silenced (`SILENCED_SYSTEM_CHECKS`) SHALL NOT block startup, whatever its level. Validation SHALL also run the framework's deployment checks, whose warnings SHALL be logged without blocking. Validation SHALL cover every numeric, interval and structured setting the application reads, including job and sync settings (attempts, cooldown, stale-after and recovery intervals), GitHub request caps and timeouts, OAuth state limits, repository grace and retry windows, repository stale-after windows (each positive), discovery query shares (with a positive total), the number of trusted proxies (a non-negative integer), the Content Security Policy values (single-line text), analysis concurrency, session lifetime, the Redis socket timeout, and the experience thresholds (known signals, each a pair of non-negative numbers in order), and the request limits (each a positive whole number per second, minute, hour or day), so a value that would loop, never finish or fail every job blocks startup instead. A setting of the wrong type SHALL be reported as a configuration error, never crash validation. Every serving entry point SHALL default to the same settings module, so the web tier and the workers never run under different settings by accident.

#### Scenario: Invalid configuration blocks the web server
- **WHEN** the production web server starts with an invalid required setting (for example empty token encryption keys)
- **THEN** it exits with an error naming the failed check, before accepting any request

#### Scenario: Invalid configuration blocks the worker
- **WHEN** a background worker or the scheduler starts with production settings and an invalid required setting
- **THEN** it exits with an error naming the failed check, before running any job

#### Scenario: Zero recovery interval
- **WHEN** a process starts with production settings and `JOB_RECOVERY_INTERVAL_SECONDS` set to 0
- **THEN** it exits with an error naming the setting, instead of scheduling recovery in a loop

#### Scenario: Malformed experience thresholds
- **WHEN** a process starts with production settings and an `EXPERIENCE_THRESHOLDS` entry that names an unknown signal, is not a pair of non-negative numbers, or has its intermediate threshold above its experienced one
- **THEN** it exits with an error naming the setting, instead of failing every profile analysis

#### Scenario: Settings module not set
- **WHEN** the web server, worker or scheduler starts without an explicit settings module
- **THEN** all of them use the production settings

#### Scenario: Silenced check
- **WHEN** a process starts with production settings, a check reports an error, and that check's id is in `SILENCED_SYSTEM_CHECKS`
- **THEN** the process starts

#### Scenario: Negative proxy count
- **WHEN** a process starts with production settings and `NUM_PROXIES` set to -1
- **THEN** it exits with an error naming the setting, instead of failing or trusting a client-chosen address on forwarded requests

#### Scenario: Discovery without searches
- **WHEN** a process starts with production settings and every `DISCOVERY_QUERY_SHARES` value set to 0
- **THEN** it exits with an error naming the setting

#### Scenario: Request limit with a typing error
- **WHEN** a process starts with production settings and `THROTTLE_ANON` set to `60 per minute`, `60`, `0/min` or an empty text
- **THEN** it exits with an error naming the setting, instead of answering requests with a server error or refusing them all

#### Scenario: Setting added without a check
- **WHEN** a numeric or structured setting is added that no check names
- **THEN** the test suite fails and names the setting

### Requirement: API availability without the cache
Requests that read or write only PostgreSQL SHALL keep working when the cache (Redis) is unavailable. Sessions SHALL be stored in and read from PostgreSQL, without depending on the cache. When request throttling cannot reach the cache, the problem SHALL be logged as a warning without request data, and throttle checks in the same process SHALL count in local process memory instead for a configured backoff (default 30 seconds): requests stay limited per process and do not each wait for the cache's connection timeout. Throttling SHALL return to the shared cache on its own once the cache is reachable again.

#### Scenario: Redis down during a dashboard read
- **WHEN** Redis is unreachable and a signed-in user requests `GET /api/v1/recommendations`
- **THEN** the system responds with HTTP 200 and the user's recommendations from PostgreSQL, and the user stays signed in

#### Scenario: Throttle cache error backs off
- **WHEN** Redis is unreachable and one process serves two API requests within the backoff period
- **THEN** both requests are answered, a warning is logged, and only the first request tries the cache for throttling

#### Scenario: Limits still apply during an outage
- **WHEN** Redis is unreachable and one client goes over a throttle limit within one process
- **THEN** the request over the limit gets HTTP 429

#### Scenario: Throttling resumes
- **WHEN** Redis becomes reachable again and the backoff period has passed
- **THEN** requests are counted against their throttle limits again, and requests over the limit get HTTP 429

#### Scenario: Existing sessions keep working
- **WHEN** a user signed in before the session storage change and makes a request afterwards
- **THEN** the session is still valid and the request is authenticated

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

### Requirement: Answers are not stored
Every JSON response, including errors, SHALL tell browsers and proxies not to store it (`Cache-Control: private, no-store`). A response that already carries a `Cache-Control` header SHALL keep it.

#### Scenario: Personal data
- **WHEN** a signed-in user requests their recommendations
- **THEN** the response carries `Cache-Control: private, no-store`

#### Scenario: Error
- **WHEN** a request without a session is refused with HTTP 401
- **THEN** the response carries the same header

#### Scenario: View with its own rule
- **WHEN** a view sets `Cache-Control` itself
- **THEN** that header is sent unchanged

#### Scenario: Admin page
- **WHEN** a staff member opens an admin page
- **THEN** the admin's own `Cache-Control` header is unchanged

### Requirement: Database schema at startup
Every process that serves requests or runs background jobs with production settings SHALL refuse to start while the database lacks a migration of the running code, and SHALL name how many are missing and the command that applies them. A database with migrations the code does not know SHALL NOT block the start, so that an older version can be started again. When the database cannot be reached, the process SHALL log a warning and start. Applying migrations SHALL stay possible at any time.

#### Scenario: Migrations missing
- **WHEN** the production web server, worker or scheduler starts and two migrations are not applied
- **THEN** it exits with an error that says so, before accepting a request or running a job

#### Scenario: Older version started again
- **WHEN** the previous version starts on a database that the newer version already migrated
- **THEN** it starts

#### Scenario: Database down
- **WHEN** a process starts while the database cannot be reached
- **THEN** it logs a warning without connection details and starts, and answers once the database is back

#### Scenario: Applying the migrations
- **WHEN** an operator runs the migration command with production settings on a database that is behind
- **THEN** the command is not blocked by this check

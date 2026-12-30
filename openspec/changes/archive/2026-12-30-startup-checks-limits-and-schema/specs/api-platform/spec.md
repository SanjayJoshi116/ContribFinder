## ADDED Requirements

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

## MODIFIED Requirements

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

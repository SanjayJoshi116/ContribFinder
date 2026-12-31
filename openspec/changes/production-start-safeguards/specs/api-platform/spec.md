## ADDED Requirements

### Requirement: Example values are refused in production
A process with production settings SHALL refuse to start with a secret key shorter than 50 characters, without the GitHub client ID or client secret, or with a frontend address or sign-in callback address that does not use HTTPS, has no host name, or names the own machine (`localhost` or a loopback address). The error SHALL name the setting and SHALL NOT contain its value when it is a secret. Other settings modules SHALL accept these values.

#### Scenario: Example secret key
- **WHEN** a production process starts with `DJANGO_SECRET_KEY=change-me`
- **THEN** it exits with an error that names the setting and not its value

#### Scenario: No GitHub credentials
- **WHEN** a production process starts without `GITHUB_CLIENT_ID` or `GITHUB_CLIENT_SECRET`
- **THEN** it exits with an error that names them

#### Scenario: Frontend address left at its default
- **WHEN** a production process starts without `FRONTEND_URL`
- **THEN** it exits with an error that names the setting

#### Scenario: Frontend address without a scheme
- **WHEN** a production process starts with `FRONTEND_URL=example.com`
- **THEN** it exits with an error that says that the address must start with `https://`

#### Scenario: Local development
- **WHEN** the development settings are used with the values of `.env.example`
- **THEN** none of these errors is reported

### Requirement: Database connection time limit
Connecting to the database SHALL give up after 5 seconds per address, unless the configured database address sets its own limit. The limit SHALL apply to connecting only, never to the time a query, a migration or a job takes.

#### Scenario: Database address does not answer
- **WHEN** the health address is requested and the database's address accepts no connection and refuses none
- **THEN** the answer is HTTP 503, a few seconds after the request

#### Scenario: Own limit
- **WHEN** `DATABASE_URL` ends with `?connect_timeout=10`
- **THEN** 10 seconds apply

### Requirement: Health probes by address
The system SHALL answer `/api/v1/health/` whatever host name the request carries, because load balancers call a server by its IP address. Every other address SHALL keep refusing unknown host names.

#### Scenario: Probe by IP address
- **WHEN** production allows only the host `app.example.com` and a probe requests `http://10.0.0.5/api/v1/health/`
- **THEN** it gets the normal health answer

#### Scenario: Other page with an unknown host
- **WHEN** a request with that host asks for any other address
- **THEN** the answer is HTTP 400

### Requirement: Encrypted Redis connection
The system SHALL accept an encrypted Redis address (`rediss://`) for the cache, the task queue and the health check, and all three SHALL check the server's certificate. An encrypted address that does not ask for this explicitly SHALL be reported as a configuration error that says what to add. An address without encryption SHALL keep working.

#### Scenario: Encrypted address with certificate check
- **WHEN** the web server, worker and scheduler start with `REDIS_URL=rediss://redis.example.com:6380/0?ssl_cert_reqs=required`
- **THEN** they start, and a server with an untrusted certificate is refused by cache, queue and health check

#### Scenario: Certificate check not requested
- **WHEN** a production process starts with a `rediss://` address without `ssl_cert_reqs=required`
- **THEN** it exits with an error that names `REDIS_URL` and the ending to add, without the address itself

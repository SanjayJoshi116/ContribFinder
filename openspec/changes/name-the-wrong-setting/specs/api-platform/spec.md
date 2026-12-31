## ADDED Requirements

### Requirement: Unreadable settings are named
With any settings module, a number, switch or log level that cannot be read SHALL stop the start with a configuration error that names the setting and says what is expected. The error SHALL NOT repeat the value. A switch SHALL accept only the known words for yes (`true`, `on`, `ok`, `y`, `yes`, `1`) and no (`false`, `off`, `n`, `no`, `0`), in any case. A log level SHALL be accepted in any case.

An empty value SHALL mean the default for numbers, switches, the log level, the database address, the frontend address and the sign-in callback address. An empty list SHALL stay an empty list, and an empty request limit SHALL stay an error.

#### Scenario: Text where a number is expected
- **WHEN** the application starts with `GITHUB_MAX_PAGES=ten`
- **THEN** it stops with an error that names `GITHUB_MAX_PAGES` and says that a whole number is expected

#### Scenario: Unknown switch value
- **WHEN** the application starts with production settings and `SECURE_SSL_REDIRECT=enabled`
- **THEN** it stops with an error that names the setting, instead of turning the redirect off

#### Scenario: Unknown log level
- **WHEN** the application starts with `LOG_LEVEL=loud`
- **THEN** it stops with an error that names `LOG_LEVEL` and lists the levels

#### Scenario: Log level in small letters
- **WHEN** the application starts with `LOG_LEVEL=info`
- **THEN** it starts and logs at that level

#### Scenario: Empty number
- **WHEN** the application starts with `GITHUB_MAX_PAGES=`
- **THEN** it uses the default

#### Scenario: Empty address
- **WHEN** the application starts with `DATABASE_URL=` or `FRONTEND_URL=`
- **THEN** it uses the default address

#### Scenario: Empty list of entry labels
- **WHEN** the application starts with `ISSUES_ENTRY_LABELS=`
- **THEN** no entry labels are used

### Requirement: Misspelled settings are pointed out
When the application reads a local `.env` file, the configuration checks SHALL warn about each name in it that no setting has but that closely resembles one, and SHALL name the setting it resembles. The warning SHALL NOT contain any value and SHALL NOT block the start. A name that resembles no setting SHALL NOT be reported, because the file may hold names of other programs.

#### Scenario: Typing error in a name
- **WHEN** `.env` contains `DISCOVERY_MAX_QUERYS=3` and the checks run
- **THEN** a warning names it and suggests `DISCOVERY_MAX_QUERIES`

#### Scenario: Name of another program
- **WHEN** `.env` contains `GITHUB_TOKEN` or `COMPOSE_PROJECT_NAME`
- **THEN** no warning is given for it

#### Scenario: No file is read
- **WHEN** the application runs without reading a `.env` file, as in the tests or in a container
- **THEN** no names are compared

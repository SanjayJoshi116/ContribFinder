## ADDED Requirements

### Requirement: CI starts the production image
For every pull request and every push to `main`, CI SHALL build the backend image as a deployment would, apply the migrations with it, and start the web server, a worker and the scheduler from it with production settings, a database and Redis. It SHALL fail unless the health address reports database and Redis as `ok`, a periodic task sent by the scheduler has been completed by the worker, and a style file of the admin is served. On failure it SHALL show the logs of the three processes. It SHALL use no stored secret and publish no image.

#### Scenario: Everything works
- **WHEN** the image is sound
- **THEN** the job passes

#### Scenario: Package missing in production
- **WHEN** the backend imports a package at run time that is declared only for development
- **THEN** the job fails, although the tests pass

#### Scenario: Worker does not start
- **WHEN** the web server starts and the worker does not
- **THEN** the job fails within its time limit and shows the worker's log

### Requirement: Production image without development tools
The backend image SHALL by default contain only the packages the application needs to run, in the locked versions. The Docker development mode SHALL keep the test and lint tools.

#### Scenario: Default build
- **WHEN** the image is built without further options
- **THEN** the test runner is not installed in it

#### Scenario: Development mode
- **WHEN** `docker compose up --build` builds the image
- **THEN** the tests can be run in the backend container

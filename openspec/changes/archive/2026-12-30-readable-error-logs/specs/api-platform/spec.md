## MODIFIED Requirements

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

## ADDED Requirements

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

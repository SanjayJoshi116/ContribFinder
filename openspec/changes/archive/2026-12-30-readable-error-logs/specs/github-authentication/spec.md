## MODIFIED Requirements

### Requirement: GitHub credential protection
The system SHALL store the GitHub access token encrypted at rest. It SHALL NOT include the token, the authorization code or the client secret in any API response, URL, log entry or error report. As a backstop, log output SHALL mask credential values (access and refresh tokens, client secret, authorization code, OAuth `state`, any `Authorization` header value, and the password inside an address such as `scheme://user:password@host`) whether they appear as query parameters, quoted or unquoted `key=value` pairs, JSON or dictionary entries, or GitHub token strings. Names that only end in `code` or `state`, such as `error_code`, SHALL NOT be masked. Masking SHALL never cause the logging call itself to fail.

#### Scenario: Token is encrypted in storage
- **WHEN** a GitHub account is stored after successful sign-in
- **THEN** the persisted token value is ciphertext that differs from the plaintext token, and the server can decrypt it back to the original

#### Scenario: Token never reaches the client
- **WHEN** any authenticated API endpoint returns user or account data
- **THEN** the response body contains no access token, authorization code or client secret

#### Scenario: Token never logged
- **WHEN** sign-in succeeds or fails and log output is captured
- **THEN** no captured log line contains the access token, authorization code or client secret

#### Scenario: Quoted and structured credential forms
- **WHEN** a log line contains `client_secret='…'`, `access_token="…"`, `{'state': '…'}` or `Authorization: token …` with a value in any format
- **THEN** the captured line shows the key with the value masked

#### Scenario: Malformed log call
- **WHEN** code makes a log call whose arguments do not match its format string
- **THEN** the call returns normally to its caller, and a masked line is still emitted

#### Scenario: Password in an address
- **WHEN** a log line contains `postgres://user:secret@host/db` or `redis://:secret@host:6379/1`
- **THEN** the password is masked, and scheme, user and host stay readable

#### Scenario: Harmless codes
- **WHEN** a log line contains `error_code=rate_limited`, `status_code=404` or `exit_code=1`
- **THEN** the values stay readable, while `code=…`, `state=…`, `code_verifier=…` and `oauth_state=…` are masked

## ADDED Requirements

### Requirement: Only scopes for public profile data
The configured GitHub scopes SHALL be limited to `read:user` and `user:email`; the default SHALL be none. Any other scope SHALL be reported as a configuration error that names it and the allowed ones, and a process with production settings SHALL refuse to start with it.

#### Scenario: Scope for private code
- **WHEN** a process starts with production settings and `GITHUB_OAUTH_SCOPES=repo`
- **THEN** it exits with an error that names `repo` and the allowed scopes

#### Scenario: One allowed and one forbidden scope
- **WHEN** the configured scopes are `read:user` and `public_repo`
- **THEN** the error names `public_repo` only

#### Scenario: Default
- **WHEN** no scopes are configured
- **THEN** no error is reported, and the sign-in requests no scopes

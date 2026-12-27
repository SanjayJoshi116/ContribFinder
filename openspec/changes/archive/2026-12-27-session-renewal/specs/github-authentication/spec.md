## MODIFIED Requirements

### Requirement: Session length
A session started by GitHub sign-in SHALL end a configured time (default 14 days) after the sign-in or its last renewal. Asking for the current identity, which the app does when it is opened and used, SHALL renew it when the last sign-in or renewal is at least one day old. A renewal SHALL NOT move the end beyond a configured limit (default 90 days) after the sign-in. Starting another sign-in, signing out other devices or any other request SHALL NOT extend a session. A session without a recorded sign-in time SHALL NOT be renewed.

#### Scenario: Other devices signed out late
- **WHEN** a user signed in 13 days ago, sessions last 14 days, and they sign out other devices
- **THEN** their own session still ends one day later

#### Scenario: Used regularly
- **WHEN** a user signed in 10 days ago and opens the app
- **THEN** the session, and its cookie, now end 14 days from now

#### Scenario: Renewed today already
- **WHEN** the session was renewed 3 hours ago and the user opens the app again
- **THEN** nothing is written and the end stays the same

#### Scenario: Limit reached
- **WHEN** a user signed in 85 days ago, has used the app every day and opens it
- **THEN** the session ends 5 days from now

#### Scenario: Not used
- **WHEN** a user signs in and does not open the app for 14 days
- **THEN** the session has ended

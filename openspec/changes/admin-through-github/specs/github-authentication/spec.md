## ADDED Requirements

### Requirement: Staff sign-in
The administration interface SHALL NOT accept a password. Opening it signed out SHALL lead to the GitHub sign-in, with its limits and audit entries. A signed-in user who is not staff SHALL be refused, without starting another sign-in. A signed-in staff member SHALL reach it without a further step. After the sign-in the user SHALL land on the app's normal page, as after any sign-in.

#### Scenario: Opened signed out
- **WHEN** someone opens a page of the administration interface without a session
- **THEN** they are led to the GitHub sign-in, and no form for a password is shown

#### Scenario: Password sent anyway
- **WHEN** a client posts a correct user name and password of an account with a password to the login address
- **THEN** no session is created

#### Scenario: Not staff
- **WHEN** a signed-in user who is not staff opens the administration interface
- **THEN** the answer is HTTP 403, and no sign-in is started

#### Scenario: Staff
- **WHEN** a staff member is signed in through GitHub and opens the administration interface
- **THEN** it is shown

### Requirement: Granting staff access
A management command SHALL give a user who signs in with GitHub full access to the administration interface, named by the GitHub user name, and SHALL take it away again. It SHALL refuse a user who is not known or not active. Taking it away SHALL take effect with the next request. Each change SHALL be recorded in the audit trail without a network address; repeating a command SHALL change and record nothing.

#### Scenario: Granted
- **WHEN** an operator runs the command for a GitHub user who has signed in before
- **THEN** that user can open the administration interface with their existing session, and an audit entry exists

#### Scenario: Taken away
- **WHEN** an operator takes the access away while that user has the administration interface open
- **THEN** the next page they open there is refused, and they stay signed in to the app

#### Scenario: Unknown user
- **WHEN** the command names a GitHub user who never signed in
- **THEN** it fails with a message that says to sign in first, and changes nothing

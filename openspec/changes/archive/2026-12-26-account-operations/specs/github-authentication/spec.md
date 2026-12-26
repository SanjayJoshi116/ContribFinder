## ADDED Requirements

### Requirement: Staff changes to GitHub users
The administration interface SHALL NOT let staff delete a user who signs in with GitHub, one by one or in bulk, and SHALL NOT let them change that user's sign-in name or active state by editing the user. Deactivating and reactivating SHALL be separate actions. Staff accounts that do not sign in with GitHub SHALL keep the normal behaviour.

#### Scenario: Delete refused
- **WHEN** a staff member opens a GitHub user in the administration interface, or selects several users in the list
- **THEN** no way to delete them is offered, and a deletion request sent anyway is refused

#### Scenario: Sign-in name protected
- **WHEN** a staff member submits the user form with another sign-in name for a GitHub user
- **THEN** the name is unchanged, and the user's next sign-in reaches the same account

#### Scenario: Staff account
- **WHEN** a staff member edits a staff account that does not sign in with GitHub
- **THEN** its name and active state can be changed

### Requirement: Deactivating a user
Deactivating a user SHALL cancel their active jobs, delete the stored GitHub credential, ask GitHub in the background to revoke the authorization, and end all their sessions, together or not at all. Their data SHALL be kept, and no periodic work SHALL start for them. Reactivating SHALL allow sign-in again and SHALL NOT restore the credential. Both SHALL be recorded in the audit trail without any credential or network address.

#### Scenario: Deactivated
- **WHEN** a staff member deactivates a user with a running sync
- **THEN** the sync is cancelled, the credential is deleted, its revocation is queued, later requests from the user's sessions are unauthenticated, and an `account_deactivated` entry exists

#### Scenario: Reactivated
- **WHEN** the user is reactivated and signs in with GitHub
- **THEN** they reach their existing account and data with a new credential, and an `account_reactivated` entry exists

#### Scenario: Deactivated during a sign-in
- **WHEN** a staff member deactivates a user whose sign-in is storing a new credential at that moment
- **THEN** no credential is stored afterwards, and the new one's revocation is queued

#### Scenario: No GitHub connection
- **WHEN** a staff member deactivates a user who disconnected GitHub earlier
- **THEN** the user is deactivated and no revocation is queued

### Requirement: Finishing an encryption key rotation
The system SHALL provide an operator command that encrypts every stored GitHub credential with the newest configured key. It SHALL report how many were re-encrypted, how many already used the newest key and how many no configured key can read, and SHALL NOT print any credential or ciphertext. It SHALL NOT overwrite a credential that a sign-in stored meanwhile, and SHALL be safe to run again.

#### Scenario: Rotation finished
- **WHEN** the keys are `new,old`, two credentials use the old key, and the operator runs the command
- **THEN** both can be read with `new` alone, and the report says 2 re-encrypted and 0 unreadable

#### Scenario: Run again
- **WHEN** the operator runs the command a second time
- **THEN** nothing is written, and every credential is reported as already using the newest key

#### Scenario: Unreadable credential
- **WHEN** a stored credential was encrypted with a key that is no longer configured
- **THEN** it is left as it is and counted as unreadable, and the others are still processed

#### Scenario: Sign-in during the run
- **WHEN** a user signs in after the command read their credential and before it writes
- **THEN** the credential from the sign-in stays stored

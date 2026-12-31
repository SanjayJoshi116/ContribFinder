## ADDED Requirements

### Requirement: Browser tests of the ways to leave
Browser tests SHALL cover logging out, signing out other devices, disconnecting GitHub and deleting the account. Each SHALL check where the user ends and that the ended session opens no signed-in page any more.

#### Scenario: Log out
- **WHEN** a signed-in user logs out and the browser then sends the old session again
- **THEN** the user is on the sign-in page both times

#### Scenario: Sign out other devices
- **WHEN** a user is signed in on two devices and ends the other sessions on the first
- **THEN** the first stays signed in, and the second is sent to the sign-in page at its next request

#### Scenario: Disconnect GitHub
- **WHEN** the user confirms "Disconnect GitHub"
- **THEN** the user is on the sign-in page and the old session is refused

#### Scenario: Delete the account
- **WHEN** the user opens the dialog, cancels, opens it again and confirms
- **THEN** after the cancel the account page is unchanged, and after the confirmation the user is on the sign-in page and the old session is refused

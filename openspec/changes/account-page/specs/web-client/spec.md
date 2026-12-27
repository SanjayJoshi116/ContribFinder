## ADDED Requirements

### Requirement: Account page
The SPA SHALL provide an account page at `/app/account` with the GitHub connection (the connected username and "Disconnect GitHub"), the control to sign out other devices, and the data controls. Every signed-in page SHALL link to it from the header with the accessible name "Account", also at phone width. The page SHALL work without a completed sync and SHALL NOT redirect to onboarding. Only one account action SHALL run at a time. The dashboard SHALL NOT repeat these controls.

#### Scenario: Opened from the dashboard
- **WHEN** a signed-in user follows "Account" in the header
- **THEN** the account page shows the GitHub connection, the control for other devices and the data controls

#### Scenario: First sync failed
- **WHEN** a user whose first sync failed is on the onboarding page and follows "Account"
- **THEN** the account page opens, and they can disconnect GitHub or delete their account

#### Scenario: After deleting GitHub data
- **WHEN** a user deletes their GitHub data on the account page
- **THEN** they are taken to onboarding, and can still open the account page from there

#### Scenario: Signed out
- **WHEN** a signed-out visitor opens `/app/account`
- **THEN** the sign-in page is shown

## MODIFIED Requirements

### Requirement: Control to sign out other devices
The account page SHALL offer "Sign out other devices" with a text saying that nothing is deleted. It SHALL say when it worked and when it failed. It SHALL NOT run together with logging out, disconnecting or a deletion.

#### Scenario: Success
- **WHEN** the user uses the control and the request succeeds
- **THEN** the page says that other devices are signed out, and the user stays on the page

#### Scenario: Failure
- **WHEN** the request fails
- **THEN** a message next to the control says so, and the control can be used again

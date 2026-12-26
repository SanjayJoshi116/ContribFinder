## ADDED Requirements

### Requirement: Sign in again where a failure needs it
Wherever a signed-in page reports a failure that signing in with GitHub fixes, it SHALL offer that sign-in next to the message, and the user SHALL NOT have to log out first. This SHALL cover a failed or refused refresh on the dashboard, a failed discovery and a failed or refused keyword search. Failures that signing in does not fix SHALL NOT show it.

#### Scenario: Refresh failed on the dashboard
- **WHEN** the last refresh failed because GitHub access was revoked
- **THEN** the dashboard shows the message with a link to sign in with GitHub again

#### Scenario: Discovery and search
- **WHEN** a discovery or a keyword search failed for the same reason
- **THEN** the discovery card or the search page shows the same link

#### Scenario: Rate limit
- **WHEN** the last refresh failed because GitHub is limiting requests
- **THEN** no sign-in link is shown

### Requirement: Return to the page after sign-in
When the session ends or a signed-out visitor opens a signed-in page, the sign-in page SHALL keep that page's path and search, and signing in from there SHALL return to it. Signing in again from a signed-in page SHALL return to that page. Logging out, disconnecting and deleting the account SHALL NOT keep a page. A signed-in user who opens a sign-in address with a kept page SHALL go to that page, and a kept value that is not a signed-in page of the app SHALL be ignored.

#### Scenario: Session ended on a detail page
- **WHEN** the session ends on `/app/recommendations/12` and the user signs in again
- **THEN** they are back on `/app/recommendations/12`

#### Scenario: Link opened while signed out
- **WHEN** a signed-out user opens `/app?page=2` and signs in
- **THEN** they are on `/app?page=2`, and the sign-in page showed no session-ended notice

#### Scenario: Reload of the sign-in page
- **WHEN** the user reloads the sign-in page before signing in
- **THEN** signing in still returns to the kept page

#### Scenario: Logged out on purpose
- **WHEN** a user logs out on `/app/saved` and signs in again
- **THEN** they land on the dashboard

### Requirement: Control to sign out other devices
The dashboard SHALL offer "Sign out other devices" with a text saying that nothing is deleted. It SHALL say when it worked and when it failed. It SHALL NOT run together with logging out, disconnecting or a deletion.

#### Scenario: Success
- **WHEN** the user uses the control and the request succeeds
- **THEN** the page says that other devices are signed out, and the user stays on the page

#### Scenario: Failure
- **WHEN** the request fails
- **THEN** a message next to the control says so, and the control can be used again

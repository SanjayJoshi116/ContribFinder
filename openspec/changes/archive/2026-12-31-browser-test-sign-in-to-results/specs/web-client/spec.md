## ADDED Requirements

### Requirement: Browser test from sign-in to the first recommendations
A browser test SHALL start on the sign-in page without a session, sign in through a local stand-in for GitHub, and end at a recommended project of that new developer with a matching issue, without seeded data for that developer. All steps between SHALL run the app's own code. The stand-in SHALL refuse a sign-in whose client, return address, code or verifier is wrong. A request of the app that the stand-in does not know SHALL fail the test, naming the address. Only the configuration of the browser tests SHALL be able to use the stand-in, and no browser test SHALL send a request to the real GitHub.

#### Scenario: First visit
- **WHEN** a visitor chooses "Continue with GitHub" for the first time
- **THEN** the test sees the profile with a skill from the developer's repositories and a recommended project with its reasons and an issue

#### Scenario: Wrong verifier
- **WHEN** the app sends a verifier that does not fit the challenge of the sign-in
- **THEN** the stand-in refuses the code and the test fails on the sign-in page

#### Scenario: New request
- **WHEN** a change makes the app ask GitHub for an address the stand-in does not know
- **THEN** the test fails and names the address

#### Scenario: Access revoked
- **WHEN** a user disconnects GitHub or deletes the account in a browser test
- **THEN** the stand-in has been asked to revoke that user's access

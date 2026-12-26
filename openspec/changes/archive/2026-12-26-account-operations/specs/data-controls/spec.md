## ADDED Requirements

### Requirement: Audit entry retention
The system SHALL remove the client address hash from audit entries older than a configured period (default 90 days) and SHALL delete failed sign-in entries older than a configured period (default 90 days), at least once a day. Other audit entries SHALL be kept. The privacy page SHALL state both periods.

#### Scenario: Old address hash removed
- **WHEN** a sign-in entry is 91 days old and the daily cleanup runs
- **THEN** the entry still exists with its action, outcome and time, and holds no address hash

#### Scenario: Old failed sign-in deleted
- **WHEN** a failed sign-in entry is 91 days old and the daily cleanup runs
- **THEN** the entry no longer exists

#### Scenario: Recent and other entries kept
- **WHEN** the daily cleanup runs
- **THEN** a failed sign-in from 10 days ago keeps its address hash, and an account deletion entry from two years ago still exists

#### Scenario: Privacy page
- **WHEN** a visitor reads the audit entries category on the privacy page
- **THEN** it says how long address hashes and failed sign-ins are kept

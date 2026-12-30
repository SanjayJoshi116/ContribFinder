## ADDED Requirements

### Requirement: Offer note on an issue
The issue detail endpoint SHALL return when somebody last offered to work on the issue, or null when no offer was seen. The issue page SHALL then say "Somebody offered to work on this on" and the date. Without an offer the page SHALL NOT say that nobody works on it. An offer SHALL NOT change an issue's score.

#### Scenario: Offer shown
- **WHEN** the user opens a relevant issue with an offer of 16 December 2026
- **THEN** the page says that somebody offered to work on it on that date

#### Scenario: No offer seen
- **WHEN** no offer was seen for an issue
- **THEN** the page says nothing about offers

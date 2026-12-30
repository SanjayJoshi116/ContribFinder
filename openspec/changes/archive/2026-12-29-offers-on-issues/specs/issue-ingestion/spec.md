## ADDED Requirements

### Requirement: Offers to work on an issue
When a repository's issues are refreshed, the system SHALL read one page of the repository's most recent issue comments and store, per open stored issue, the time of the newest comment in which somebody offers to work on it. An offer is a comment that holds one of a maintained list of phrases (such as "I'd like to work on this", "can I take this", "I'll open a PR", "assign me"), outside quoted lines and code. A question for help and the description of a workaround SHALL NOT count. Comments of owners, members and collaborators of the repository and of bots SHALL NOT count. The request SHALL be left out when no open issue with comments changed since the last issue refresh. An offer stored earlier SHALL be kept while its issue is stored and no newer one is found. Texts and authors of comments SHALL NOT be stored, cached or logged. A failure of this request SHALL be a failure of the issue fetch.

#### Scenario: Offer found
- **WHEN** a person from outside the project commented "I'd like to pick this up if that's okay" on open issue 28 on 5 December
- **THEN** the repository has an offer for issue 28 with that date, and neither the text nor the person is stored

#### Scenario: Member's comment
- **WHEN** a member of the project comments "All yours if you want to pick it up"
- **THEN** no offer is stored for that issue

#### Scenario: Quoted offer
- **WHEN** a comment only quotes another person's "I'd like to work on this" and adds a question
- **THEN** it is not an offer

#### Scenario: Question for help
- **WHEN** somebody asks "How can I fix this?" or writes "I can fix this by downgrading to 1.2"
- **THEN** it is not an offer

#### Scenario: Nothing changed
- **WHEN** no open issue with comments changed since the last issue refresh
- **THEN** no comments are requested and the stored offers stay

#### Scenario: Older offer beyond the page
- **WHEN** an offer was stored last week and the newest page of comments no longer reaches back to it
- **THEN** the offer stays stored while the issue is

#### Scenario: Issue closed
- **WHEN** an issue with an offer is no longer among the stored issues
- **THEN** its offer is removed

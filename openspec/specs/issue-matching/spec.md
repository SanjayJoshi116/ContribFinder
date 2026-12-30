# issue-matching Specification

## Purpose

Points each developer at concrete issues in their recommended repositories that fit their demonstrated technologies and experience, explains why, and shows each issue with GitHub data kept apart from ContribFinder's analysis.
## Requirements
### Requirement: Eligible issues
An issue SHALL be eligible for matching only when it is open, not locked, has no assignee, and was updated on GitHub within a configured age (default 365 days). Ineligible issues SHALL NOT be recommended.

#### Scenario: Assigned issue
- **WHEN** an issue that otherwise matches the developer has an assignee
- **THEN** it is not recommended

### Requirement: Issue relevance
For each recommendation, the system SHALL score the repository's eligible issues for the developer from 0.0 to 1.0 using: technology match (the issue's technologies the developer has demonstrated, weighted by confidence), difficulty fit (the issue's difficulty against the developer's internal experience level, from a configured table, with `unknown` difficulty given a configured neutral value), and approachability (`good_first_issue` and `help_wanted` labels). The weights and table SHALL belong to the active scoring configuration. An issue SHALL be relevant only when its score reaches the configured minimum and its technology match or its approachability adds to its score; a part whose weight is 0 adds nothing, so it neither makes an issue relevant nor counts the issue as mentioning the developer's technologies. The system SHALL keep the best relevant issues per recommendation, up to a configured number (default 5), ranked by score, then most recently updated. Scoring SHALL use stored data only and SHALL be deterministic.

#### Scenario: Matching issue kept
- **WHEN** a recommended Django repository has an eligible beginner issue mentioning Django and the developer has Django skills
- **THEN** the issue is among the recommendation's relevant issues

#### Scenario: Unrelated issue
- **WHEN** an eligible issue mentions none of the developer's technologies and has no approachability label
- **THEN** it is not a relevant issue

#### Scenario: Part with weight 0
- **WHEN** the configuration's issue technology weight is 0 and an eligible issue mentions the developer's technologies but has no approachability label
- **THEN** it is not a relevant issue

#### Scenario: Cap
- **WHEN** a recommendation has 12 relevant issues and the cap is 5
- **THEN** only the 5 best are kept

### Requirement: Issue reasons
Every relevant issue SHALL have reasons generated only from the signals that scored it: the matched technologies, the difficulty and how it fits, and the approachability labels. A signal with value 0, or whose weight is 0, SHALL produce no reason. An issue of `unknown` difficulty whose difficulty fit is above 0 SHALL have a reason saying its difficulty was not estimated. Reason texts SHALL use words, never percentages, and SHALL describe difficulty as an estimate.

#### Scenario: Reasons
- **WHEN** an issue matched Django, is estimated beginner for a beginner developer, and is labeled `good first issue`
- **THEN** its reasons name Django, the estimated beginner difficulty, and the `good first issue` label

#### Scenario: Unknown difficulty
- **WHEN** a relevant issue's difficulty is `unknown` and the configured neutral difficulty fit for the developer's level is above 0
- **THEN** its reasons include one saying the difficulty was not estimated, and no reason names a difficulty level

### Requirement: Relevant issues follow their recommendation
Relevant issues SHALL be regenerated with their recommendation and SHALL NOT outlive it. A dismissed recommendation's issues SHALL disappear with it.

#### Scenario: Issue closed between generations
- **WHEN** a relevant issue is closed and the repository's issues are refreshed before the next generation
- **THEN** the next generation no longer lists it

### Requirement: Issue detail endpoint
The system SHALL provide `GET /api/v1/issues/{id}` for an issue that is a relevant issue of one of the requesting user's current recommendations, and SHALL return 404 otherwise. The response SHALL separate GitHub data (repository full name, number, title, body as plain text, raw labels, state, comment count, creation and update times, URL) from ContribFinder analysis (canonical labels, contribution type and its evidence, estimated difficulty and its evidence, technologies with the developer's matched ones marked, reasons, and the recommendation it belongs to). It SHALL NOT contain a numeric score. It SHALL return 401 when signed out.

#### Scenario: Own issue
- **WHEN** a user requests a relevant issue of one of their recommendations
- **THEN** the response contains the GitHub data and the analysis as separate sections, without a score

#### Scenario: Not relevant to the user
- **WHEN** a user requests an issue that is not a relevant issue of any of their recommendations
- **THEN** the response is 404

### Requirement: Issue detail page
Selecting a relevant issue SHALL open an issue detail page showing the title, repository, labels, description, contribution type, estimated difficulty, match reasons and a link that opens the issue on GitHub. Content from GitHub SHALL be visually distinguishable from ContribFinder's analysis. The description SHALL be rendered as plain text, never as HTML. An `unknown` difficulty or contribution type SHALL be shown as "Not enough evidence", not as an error. When a label decided the contribution type, the page SHALL name the label's category (for example "From a documentation label"), never present the category as a label name the issue may not carry. The difficulty basis SHALL list only signals the page knows how to describe. An issue that mentions no technology SHALL say so ("No technologies mentioned"), not that evidence is missing. An issue URL whose id is not a positive integer SHALL say that the link does not point to an issue and offer the way back to the dashboard, without requesting anything.

#### Scenario: Issue page
- **WHEN** the user opens a relevant issue
- **THEN** the page shows its GitHub data and ContribFinder analysis in separate sections, and a GitHub link

#### Scenario: Unknown difficulty
- **WHEN** the issue's difficulty is `unknown`
- **THEN** the page shows "Not enough evidence" for difficulty

#### Scenario: Invalid id
- **WHEN** the user opens `/app/issues/x`
- **THEN** the page says the link does not point to an issue, links back to the dashboard, and never shows "Loading…" indefinitely

#### Scenario: Type decided by a scoped label
- **WHEN** an issue labeled `kind/docs` is classified as documentation by its label
- **THEN** the page says the type comes from a documentation label, and does not quote "documentation" as a label

#### Scenario: Unknown difficulty signal
- **WHEN** the stored difficulty evidence holds a signal the page does not know
- **THEN** that signal is left out of the difficulty basis

#### Scenario: No technologies
- **WHEN** a relevant issue mentions no technology
- **THEN** the page says "No technologies mentioned"

### Requirement: Difficulty signals are declared in the API schema

The OpenAPI schema of the issue detail endpoint SHALL describe the difficulty evidence: a list of
signals, each with a signal name from a declared set (`label`, `body_length`, `technology_count`,
`contribution_type`, `comments`), the difficulty it voted for or null, and its value; the vote
count per difficulty; and the thresholds used. The classifier SHALL write only signal names from
that set, and every name in the set SHALL have words on the issue detail page. The response body
SHALL be unchanged, and the page SHALL still skip a stored signal it does not know.

#### Scenario: Schema names the signals

- **WHEN** a client reads the OpenAPI schema
- **THEN** the issue detail's difficulty evidence lists its signals with the declared signal
  names as an enumeration

#### Scenario: New signal without words

- **WHEN** the declared set gains a signal name and the issue page has no words for it
- **THEN** the frontend type check fails

#### Scenario: Classifier writes an undeclared signal

- **WHEN** the classifier writes a signal name outside the declared set
- **THEN** the backend tests fail

#### Scenario: Unknown stored signal

- **WHEN** stored evidence holds a signal name the page does not know
- **THEN** the page leaves it out and shows the others

### Requirement: Open pull request note on an issue
The issue detail endpoint SHALL return, with the GitHub data, the time the newest such pull request was last updated, or null when none was seen. The issue detail page SHALL then say "An open pull request already mentions this issue" with the date of its last change. When none was seen, the page SHALL say nothing, because only a sample of pull requests is read.

#### Scenario: Mentioned issue
- **WHEN** the user opens an issue that an open pull request updated on 24 December says it fixes
- **THEN** the page says that an open pull request already mentions this issue, last changed on 24 December

#### Scenario: None seen
- **WHEN** no open pull request of the sample mentions the issue
- **THEN** the value is null and the page makes no statement about pull requests

### Requirement: Offer note on an issue
The issue detail endpoint SHALL return when somebody last offered to work on the issue, or null when no offer was seen. The issue page SHALL then say "Somebody offered to work on this on" and the date. Without an offer the page SHALL NOT say that nobody works on it. An offer SHALL NOT change an issue's score.

#### Scenario: Offer shown
- **WHEN** the user opens a relevant issue with an offer of 16 December 2026
- **THEN** the page says that somebody offered to work on it on that date

#### Scenario: No offer seen
- **WHEN** no offer was seen for an issue
- **THEN** the page says nothing about offers


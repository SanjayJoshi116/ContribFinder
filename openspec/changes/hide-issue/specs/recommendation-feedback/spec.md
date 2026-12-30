## ADDED Requirements

### Requirement: Hide an issue
A user SHALL be able to hide an issue that is a relevant issue of one of their current recommendations (`POST /api/v1/issues/{id}/dismiss`) and to show it again (`DELETE /api/v1/issues/{id}/dismiss`). Hiding any other issue SHALL answer 404 and change nothing. Showing an issue again SHALL succeed whether or not it was hidden, and SHALL change only the requesting user's data. Both SHALL require a CSRF token and answer 401 when signed out.

A hidden issue SHALL disappear from the user's relevant issues and issue list immediately and SHALL NOT return with a later generation, also when it is removed and stored again meanwhile. Both actions SHALL start a generation of recommendations. Other users SHALL see no difference. Hidden issues SHALL be deleted with the user's GitHub data.

Hiding SHALL record a `dismissed_issue` event and showing a hidden issue again an `undismissed_issue` event, with the issue and the snapshot any event has. In the feedback report both SHALL be counted as actions and SHALL enter no share.

#### Scenario: Hide
- **WHEN** a user hides one of the five relevant issues of a project that has a sixth matching one
- **THEN** the issue is gone at once, and after the generation the project has five relevant issues again, among them the sixth

#### Scenario: Show again
- **WHEN** the user shows the issue again
- **THEN** after the generation it is back at its old place

#### Scenario: Stored again
- **WHEN** a hidden issue drops out of a refresh and is stored again by a later one
- **THEN** it stays hidden

#### Scenario: Issue of another user
- **WHEN** user A hides an issue that is relevant only for user B
- **THEN** the response is 404 and nothing is stored

#### Scenario: Two users
- **WHEN** an issue is relevant for users A and B and A hides it
- **THEN** B still sees it

#### Scenario: Shares unchanged
- **WHEN** a user hides three issues of recommended projects
- **THEN** the feedback report counts three `dismissed_issue` events, and every share is as before

### Requirement: Hide an issue in the interface
The issue page SHALL offer to hide the issue. Once hidden, the project page SHALL open at its relevant issues. The project page SHALL list the issues the user has hidden there that are still open, each with an action to show it again; without any it SHALL show nothing about hidden issues. A failed action SHALL be said next to its control, which SHALL stay usable.

#### Scenario: Slip
- **WHEN** the user hides an issue by mistake
- **THEN** the project page that opens lists it under the hidden issues with "Show again"

#### Scenario: Failed
- **WHEN** hiding fails
- **THEN** the issue page stays open and says so next to the control

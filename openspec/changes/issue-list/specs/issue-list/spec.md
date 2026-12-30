## Purpose

Lets a developer look through the issues that fit them across all recommended projects at once, instead of opening one project after the other.

## ADDED Requirements

### Requirement: Issue list endpoint
The system SHALL provide `GET /api/v1/issues`, a paginated list of the relevant issues of the requesting user's current recommendations, best match first in a stable order. Each entry SHALL hold what a relevant issue holds in the recommendation detail, and the recommendation it belongs to (id, repository full name, match label). It SHALL NOT contain a numeric score or rank, and SHALL return 401 when signed out. The number of database queries SHALL NOT grow with the number of entries.

#### Scenario: Issues of several projects
- **WHEN** a user has three recommendations with five, two and no relevant issues
- **THEN** the list holds seven issues, each with its project, without a score

#### Scenario: Another user's issues
- **WHEN** an issue is relevant only for another user
- **THEN** it is not in the list

#### Scenario: Dismissed project
- **WHEN** the user dismisses a recommendation
- **THEN** its issues are no longer in the list

### Requirement: Issue list filters
The endpoint SHALL accept the filters `contribution_type`, `label` (`good_first_issue` or `help_wanted`) and `technology` (a catalog skill the issue mentions; HTML and CSS, which issue analysis never records, are neither accepted nor offered), combined with AND. No filter SHALL change the order. An unknown value SHALL be rejected with a 400 error.

#### Scenario: Documentation for newcomers
- **WHEN** the user filters by the type `documentation` and the label `good_first_issue`
- **THEN** only issues that are both are listed

#### Scenario: Unknown type
- **WHEN** a client filters by the type `cooking`
- **THEN** the response is 400

### Requirement: Issue list page
The signed-in app SHALL have a page "Issues", reachable from the navigation, that shows the list with its filters and pages. Each entry SHALL show the issue's title, project, contribution type, difficulty when one was estimated, top reason and notes as in the list on the project page, and SHALL link to the issue page. The filters and the page number SHALL be part of the address. The issue page SHALL lead back to the list with its filters when it was opened from there. Without any relevant issue the page SHALL say so and point to the recommendations; when filters exclude every issue it SHALL say that and offer to clear them. The list SHALL be fetched again when the recommendations change.

#### Scenario: From the list and back
- **WHEN** the user filters by documentation, opens an issue and follows the way back
- **THEN** the list shows the documentation filter again

#### Scenario: No match for the filters
- **WHEN** no relevant issue has the chosen type
- **THEN** the page says that no issue fits the filters and offers to clear them

#### Scenario: No issues yet
- **WHEN** the user has recommendations without relevant issues
- **THEN** the page says that no fitting issue was found and links to the recommendations

#### Scenario: Shared address
- **WHEN** the user reloads the page with a filter and page 2 in the address
- **THEN** the same filter and page are shown

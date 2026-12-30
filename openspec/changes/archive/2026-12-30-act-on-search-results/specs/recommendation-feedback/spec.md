## ADDED Requirements

### Requirement: Save and hide search results
A user SHALL be able to save (`POST /api/v1/saved/{repository_id}`) and dismiss (`POST /api/v1/dismissed/{repository_id}`, with the same optional reasons as for a recommendation) a repository among the results of their own latest keyword search. For any other repository both SHALL answer 404 and change nothing, without telling whether it is stored. Both SHALL require a CSRF token and answer 401 when signed out. An unknown reason SHALL be rejected with a 400 error.

Saving SHALL be idempotent, SHALL store the result's match label and reasons with the saved entry, and SHALL answer 404 for a repository the user has dismissed. Dismissing SHALL have the effects of dismissing a recommendation: the repository is never recommended, no longer saved, and leaves the recommendations when it is among them. Neither SHALL add the repository to the candidates.

The `saved`, `dismissed` and `unsaved` events of these actions SHALL hold the repository and no recommendation, match label, rank or configuration version, also when the repository is recommended, so that they count for no configuration in the feedback report.

#### Scenario: Save a result
- **WHEN** the user saves a result that is not among their recommendations
- **THEN** it is in the saved list with the match label and reasons of the search, and the candidates and recommendations are unchanged

#### Scenario: Next search
- **WHEN** the user saved a result and starts another search
- **THEN** the project stays in the saved list

#### Scenario: Hide a result
- **WHEN** the user dismisses a result with the reason `too_big`
- **THEN** it leaves the results, the hidden list shows it with this reason, and no later generation recommends it

#### Scenario: Result that is also recommended
- **WHEN** the user dismisses a result that is among their recommendations
- **THEN** it leaves both lists, and the event has no rank and no configuration version

#### Scenario: Not a result
- **WHEN** the user posts the id of a stored repository that their latest search did not return
- **THEN** the response is 404, and nothing is stored

#### Scenario: Result of another user
- **WHEN** user A posts the id of a repository that only user B's search returned
- **THEN** the response is 404, and nothing is stored

### Requirement: Save and dismiss on the search page
The results of a keyword search SHALL offer the Save and Dismiss actions of the recommendation cards, with the reasons and the undo. A failed action SHALL be said next to its control, which SHALL stay usable. After an action the search results, the saved and hidden lists and the recommendations SHALL show the new state without a reload.

#### Scenario: Undo
- **WHEN** the user dismisses a result and chooses Undo
- **THEN** the result is shown again

#### Scenario: Search replaced in another tab
- **WHEN** the user saves a result in one tab after another tab started a new search
- **THEN** the control says that saving did not work, and nothing is stored

### Requirement: Listed project whose name was taken
While the name of a saved or hidden project belongs to another repository on GitHub, `GET /api/v1/saved` and `GET /api/v1/dismissed` SHALL give the name it had and no address, and the saved-projects page SHALL say that it was renamed or deleted on GitHub instead of linking to the other repository.

#### Scenario: Hidden project replaced by another one
- **WHEN** the user has hidden `acme/tool`, and another repository now has that name
- **THEN** the hidden list shows `acme/tool` with the note and without a link, and it can still be restored

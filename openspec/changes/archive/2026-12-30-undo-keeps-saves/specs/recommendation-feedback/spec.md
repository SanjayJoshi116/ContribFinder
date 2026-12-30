## MODIFIED Requirements

### Requirement: Dismiss recommendations
A user SHALL be able to dismiss a recommendation (`POST /api/v1/recommendations/{id}/dismiss`). The recommendation SHALL disappear from the user's list immediately, and its repository SHALL NOT be recommended to that user by any later generation. The dismiss request MAY carry a reason, one of `not_my_stack`, `too_big`, `inactive` and `already_know`; a dismiss without one SHALL behave as before, and an unknown reason SHALL be rejected with a 400 error and change nothing. The reason SHALL be stored with the dismissal and its `dismissed` event, and SHALL never affect scoring or ranking. `GET /api/v1/dismissed` SHALL list dismissed repositories, each with its reason or none, and `DELETE /api/v1/dismissed/{repository_id}` SHALL restore one, after which it MAY be recommended again by the next generation. Dismissing a saved repository SHALL unsave it and record an `unsaved` event. Restoring a repository that was saved when it was dismissed SHALL save it again with its first save time, however long ago it was dismissed, and SHALL record a `saved` event with the snapshot of the save it brings back, so that the feedback report counts that save as if the repository had not been dismissed. A dismiss of a recommendation that a regeneration dropped meanwhile SHALL still dismiss the repository; its events then reference no recommendation. Save, unsave, dismiss and restore SHALL complete without a server error while a generation job for the same user is storing its result.

#### Scenario: Dismissed stays hidden
- **WHEN** a user dismisses a recommendation and recommendations are regenerated
- **THEN** that repository is not among the user's recommendations

#### Scenario: Dismiss during a generation
- **WHEN** a user dismisses a repository while a generation job is running
- **THEN** the job's result does not contain that repository

#### Scenario: Restore
- **WHEN** a user restores a dismissed repository
- **THEN** it is no longer listed as dismissed, an `undismissed` event is recorded, and a new generation is started

#### Scenario: Dismiss a saved repository
- **WHEN** a user dismisses a recommendation whose repository is saved
- **THEN** the repository is no longer saved, and `dismissed` and `unsaved` events are recorded

#### Scenario: Restore a project that was saved
- **WHEN** a user saves a recommendation, dismisses it and restores it a week later
- **THEN** it is in the saved list again with its first save time, and the feedback report has one positive outcome for it, at the rank and configuration version of the save

#### Scenario: Restore a project that was not saved
- **WHEN** a user dismisses a recommendation they had not saved and restores it
- **THEN** it is not saved, and no `saved` event is recorded

#### Scenario: Dismiss while a generation stores its result
- **WHEN** a user dismisses a recommendation at the moment their generation job stores its result
- **THEN** the dismiss succeeds, the generation completes, and the repository is not among the user's recommendations

#### Scenario: Dismiss with a reason
- **WHEN** a user dismisses a recommendation with the reason `inactive`
- **THEN** it is dismissed as without a reason, its `dismissed` event and its hidden entry carry `inactive`, and the next generation's scores are the same as for a dismissal without a reason

#### Scenario: Unknown reason
- **WHEN** a user dismisses a recommendation with the reason `boring`
- **THEN** the response is 400 and the recommendation is not dismissed

## ADDED Requirements

### Requirement: Confirm removing a saved project
The saved-projects page SHALL ask for confirmation before it removes a project that is not currently recommended, and SHALL say that the project may not be offered for saving again. Removing a project that is recommended SHALL take one action.

#### Scenario: Not recommended
- **WHEN** the user selects Remove on a saved project that is not recommended and then cancels
- **THEN** nothing is sent and the project stays saved

#### Scenario: Recommended
- **WHEN** the user selects Remove on a saved project that is recommended
- **THEN** it is removed without a question

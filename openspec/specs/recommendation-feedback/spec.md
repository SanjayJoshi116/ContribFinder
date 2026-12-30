# recommendation-feedback Specification

## Purpose

Lets developers act on their recommendations (save the ones they want to keep, dismiss the ones they don't) and records their interactions as feedback that is stored independently of the recommendations, for later analytics and evaluation.
## Requirements
### Requirement: Feedback events
The system SHALL record a feedback event for a user's recommendation interactions: `viewed`, `saved`, `unsaved`, `dismissed`, `undismissed`, `opened_repository` and `opened_issue`. Each event SHALL store the user, the repository, the recommendation it came from (when it still exists), the action, the time, and a snapshot of the recommendation's match label, rank, scoring configuration version and signal values at that moment. An `opened_issue` event SHALL also store the issue (while it still exists) and a snapshot of its number, contribution type and difficulty. Signal values SHALL NOT be returned by the API. A `dismissed` event SHALL also store the dismiss reason when the user gave one. Events SHALL remain intact when the recommendation is regenerated or removed, or when the issue is closed or removed. `POST /api/v1/recommendations/{id}/feedback` SHALL accept `viewed`, `opened_repository` and `opened_issue` for the requesting user's own recommendations; `opened_issue` SHALL require the id of one of that recommendation's relevant issues; an issue of another repository SHALL be rejected with a 400 error, and an issue that is no longer relevant when the event is recorded (closed, or dropped by a regeneration meanwhile) SHALL store no event and SHALL NOT be an error. Saved, dismissed and their reversals SHALL be recorded by the save and dismiss actions themselves. A `viewed` event for the same user and recommendation within the configured window (default 30 minutes) SHALL NOT create a second event, also when the views arrive at the same time. An interaction posted for a recommendation that no longer exists when it is recorded (dropped by a regeneration meanwhile) SHALL store no event and SHALL NOT be an error. Recording an event SHALL NOT wait for a generation job storing its result. Following a repository's or an issue's GitHub link SHALL count whether the link is clicked or opened with the middle mouse button. While the repository is recommended, following its GitHub link on the saved-projects page, or the link to its contributing guide on the project or the issue page, SHALL record `opened_repository` as well. Feedback SHALL NOT change scores or ranking.

#### Scenario: View recorded once
- **WHEN** a user opens the same recommendation's detail page twice within 30 minutes
- **THEN** one `viewed` event exists, with the match label, rank and config version the recommendation had

#### Scenario: Opened on GitHub
- **WHEN** a user follows a recommendation's GitHub link
- **THEN** an `opened_repository` event is recorded

#### Scenario: Issue opened on GitHub
- **WHEN** a user follows the GitHub link of one of a recommendation's relevant issues
- **THEN** an `opened_issue` event is recorded with that issue and its number

#### Scenario: Issue not part of the recommendation
- **WHEN** a user posts `opened_issue` with an issue id that is not a relevant issue of that recommendation
- **THEN** the response is 400 and no event is stored

#### Scenario: Feedback outlives the recommendation
- **WHEN** a recommendation that has feedback events drops out of a later regeneration
- **THEN** its feedback events still exist, with their repository and snapshot

#### Scenario: Signal values after a regeneration
- **WHEN** a user dismisses a recommendation, and later generations use other data
- **THEN** the `dismissed` event still holds the signal values the recommendation had when it was dismissed

#### Scenario: Opened issue closed later
- **WHEN** a user opened a beginner documentation issue and the issue is closed and removed
- **THEN** the event still says that it was documentation and beginner

#### Scenario: Contributing guide
- **WHEN** a user follows "Read the contributing guide" on the page of a recommended project or of one of its issues
- **THEN** an `opened_repository` event is recorded for that recommendation

#### Scenario: Saved project that is not recommended
- **WHEN** a user follows the GitHub link of a saved project that is not recommended
- **THEN** no event is recorded

#### Scenario: Someone else's recommendation
- **WHEN** user A posts feedback for a recommendation id that belongs to user B
- **THEN** the response is 404 and no event is stored

#### Scenario: No ranking effect
- **WHEN** a user has viewed a recommendation many times
- **THEN** its score and rank in the next generation are the same as without the views

#### Scenario: Simultaneous views
- **WHEN** two requests record a view of the same recommendation at the same time
- **THEN** one `viewed` event exists

#### Scenario: Opened with the middle mouse button
- **WHEN** a user opens a recommendation's GitHub link with the middle mouse button
- **THEN** one `opened_repository` event is recorded, as for a click

### Requirement: Feedback rank snapshot
A feedback event's rank snapshot SHALL be empty when the event had no recommendation, and otherwise a whole number of at least 1; the database SHALL refuse a rank of 0. Upgrading SHALL keep every stored event: an event stored with rank 0 SHALL have its rank emptied, which the feedback report already counts as no rank.

#### Scenario: Rank 0 refused
- **WHEN** any writer stores a feedback event with rank 0
- **THEN** the database refuses the row and nothing is stored

#### Scenario: Event without a recommendation
- **WHEN** a feedback event is stored with no recommendation
- **THEN** its rank is empty and the event is stored

#### Scenario: Upgrade empties a rank 0
- **WHEN** the upgrade runs while an event has rank 0
- **THEN** the event stays stored with an empty rank, and the feedback report counts it as unattributed as before

### Requirement: Save recommendations
A user SHALL be able to save and unsave a recommendation's repository (`POST` and `DELETE /api/v1/recommendations/{id}/save`). Saving SHALL be idempotent and store the save time. Every recommendation in the list and detail responses SHALL say whether its repository is saved. A saved repository SHALL stay saved when it is no longer recommended. Saving a recommendation that no longer exists, or whose repository the user has dismissed, SHALL answer 404 and SHALL store no save and no event, also when the save races a dismiss of the same repository.

#### Scenario: Save and unsave
- **WHEN** a user saves a recommendation, then unsaves it
- **THEN** the recommendation reports `saved: true`, then `saved: false`, and `saved` then `unsaved` events are recorded

#### Scenario: Saving twice
- **WHEN** a user saves an already saved recommendation
- **THEN** the save time is unchanged and no duplicate save exists

#### Scenario: Save racing a dismiss
- **WHEN** a user dismisses a recommendation in one tab while another tab saves the same recommendation
- **THEN** the repository ends dismissed and not saved, and the save either answers 404 or completes before the dismiss removes it

### Requirement: Saved projects
The system SHALL provide `GET /api/v1/saved` (paginated, most recently saved first) listing the user's saved repositories, each with the save time, the repository summary, its current activity label, and its current recommendation (id, match label and reasons) or none when it is not recommended. For a repository that is not recommended the entry SHALL also give one cause: that it matches the profile, that it does not match, the repository rule that currently excludes it (archived, fork, inactive, no license, not a code project, or unavailable on GitHub), or that the cause is unknown. A rule SHALL take precedence over the stored match. With the cause that it matches, the entry SHALL give the stored match label and reasons. `DELETE /api/v1/saved/{repository_id}` SHALL unsave a repository whether or not it is still recommended. The frontend SHALL offer a saved-projects page with these entries; an entry whose repository is not recommended SHALL say so together with its cause, SHALL show the match label and the first reason when it still matches, and SHALL NOT claim a cause that is unknown. It SHALL NOT show a score.

#### Scenario: Saved but no longer recommended
- **WHEN** a saved repository is not in the user's latest recommendations
- **THEN** it is still listed, with no current recommendation, and the page says that it is not in the current recommendations

#### Scenario: Still a match
- **WHEN** no search has found a saved project for 30 days, so that it left the candidates, and it matches the profile
- **THEN** its entry shows its match label and first reason and says that it matches but is not in the current recommendations

#### Scenario: Archived since
- **WHEN** a saved project was archived after the last generation, which had found it to match
- **THEN** its entry says that it is not recommended because it is archived, and shows no match label

#### Scenario: Cause unknown
- **WHEN** a saved project that is not recommended has not been compared with the profile yet
- **THEN** its entry says only that it is not in the current recommendations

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

### Requirement: Save and dismiss in the interface
Recommendation cards and the detail page SHALL offer Save/Saved and Dismiss actions that update without a page reload. Dismissing SHALL take one action and SHALL ask nothing first. Afterwards the notice that offers the undo SHALL also offer the reasons (not my stack, too big, inactive, already know it), each with one action; giving one SHALL be optional and SHALL neither close the notice nor restart its window. Dismissing SHALL offer an immediate undo, available for 10 seconds from the dismissal; changing filters or the page meanwhile SHALL NOT restart that window. The undo SHALL be offered once per dismissal: reloading the page or returning to it through the browser history SHALL NOT offer it again. Dismissing from the detail page SHALL return to the list page and filters it was opened from. The Save/Saved action SHALL be disabled while a save or unsave request is in flight, so its label always ends matching the stored state. Opening a recommendation's detail page SHALL record a view, and following its GitHub link SHALL record an opened-repository event, without delaying navigation; a failure to record SHALL NOT be shown as an error.

#### Scenario: Save from the card
- **WHEN** the user clicks Save on a card
- **THEN** the button becomes Saved without a reload and the project appears on the saved-projects page

#### Scenario: Dismiss with undo
- **WHEN** the user dismisses a card and then clicks Undo
- **THEN** the card disappears, then the repository is restored and no longer listed as dismissed

#### Scenario: Double click on Save
- **WHEN** the user double-clicks Save on a card
- **THEN** one save request is sent, and the button shows Saved once it completes

#### Scenario: Filter change during Undo
- **WHEN** the user dismisses a card, changes a filter 6 seconds later, and waits
- **THEN** the Undo notice closes 10 seconds after the dismissal, not 10 seconds after the filter change

#### Scenario: Reason after dismissing
- **WHEN** the user dismisses a card and chooses "Too big" in the notice
- **THEN** the notice shows "Too big" as chosen and still offers the undo, and the hidden list shows the project with the reason "Too big"

#### Scenario: Plain dismiss stays one click
- **WHEN** the user clicks Dismiss on a card
- **THEN** the card is dismissed without a reason and without any further question

#### Scenario: Undo not offered again
- **WHEN** the user dismisses from the detail page, opens another recommendation within 10 seconds and goes Back
- **THEN** the list shows no Undo notice for the earlier dismissal

#### Scenario: Dismiss from the detail page keeps the list's filters
- **WHEN** the user opens a recommendation from page 2 of the Python-filtered list and dismisses it there
- **THEN** page 2 of the Python-filtered list is shown with the Undo notice

### Requirement: Complete saved and hidden lists
The saved-projects page SHALL be able to show every saved and every hidden (dismissed) project,
however many there are. Each list SHALL load one page at a time and offer "Show more" while
further entries exist; "Show more" SHALL be disabled while a page is loading. Removing a saved
project or restoring a hidden one SHALL keep the entries already shown.

`GET /api/v1/saved` and `GET /api/v1/dismissed` SHALL continue each page after the last entry
of the previous one, ordered by save (or dismiss) time and then id, newest first: the `next` link
of a page SHALL carry an opaque `cursor` that marks that entry. A page fetched with a cursor
SHALL contain only entries older than the cursor's entry, so entries added, removed or restored
between two requests SHALL neither repeat an entry already returned nor skip one that existed
throughout. Responses SHALL keep `count` (the total), `next` and `previous`; the lists page
forward only, so `previous` SHALL always be null. A request without a cursor SHALL keep accepting
`page` and `page_size`, and its `next` link SHALL carry a cursor as well. A cursor that cannot be
read SHALL be rejected with a 400 error with code `invalid_cursor`, and a request that sends both
a cursor and a page number SHALL be rejected with a 400 error with code `cursor_with_page`. The
interface SHALL show each entry once.

#### Scenario: More than one page saved
- **WHEN** the user has 130 saved projects and opens the saved-projects page
- **THEN** the first page is listed with "Show more", and selecting it until it disappears lists all 130

#### Scenario: Restore from a later page
- **WHEN** the user has 120 hidden projects, shows them all and restores the last one
- **THEN** it leaves the hidden list, and the other 119 stay listed

#### Scenario: Unsaved in another tab between pages
- **WHEN** the user has 60 saved projects, has the first 50 shown, unsaves one of them in another tab and then selects "Show more"
- **THEN** the next page lists the remaining 10 projects, none of them already shown and none skipped

#### Scenario: Saved in another tab between pages
- **WHEN** the user has the first page of saved projects shown, saves a new project in another tab and then selects "Show more"
- **THEN** the next page starts with the project after the last one shown, not with one already listed

#### Scenario: Unreadable cursor
- **WHEN** a client requests `GET /api/v1/saved?cursor=garbage`
- **THEN** the response is 400 with error code `invalid_cursor`

#### Scenario: Page number without a cursor
- **WHEN** a client requests `GET /api/v1/saved?page=2&page_size=10` and the user has 25 saved projects
- **THEN** the response lists the 11th to 20th most recently saved, `count` is 25, `previous` is null, and `next` carries a cursor that continues with the 21st

#### Scenario: Cursor and page together
- **WHEN** a client requests `GET /api/v1/dismissed?cursor=<a valid cursor>&page=3`
- **THEN** the response is 400 with error code `cursor_with_page`

### Requirement: Failed feedback actions
When a save, unsave, dismiss, remove, restore or "Show more" request fails, the interface SHALL
say so next to the control that started it ("Couldn't save.", "Couldn't hide.", "Couldn't
remove.", "Couldn't restore.", "Couldn't load more.") and SHALL leave the control usable to try
again; the message SHALL disappear when the action is tried again or succeeds. Undoing a failed
optimistic change SHALL revert only the recommendation that action changed: a failure SHALL NOT
undo another action's change to another recommendation, whether that action is still in flight or
already confirmed. Interaction events (views, opened repository, opened issue) SHALL still never
show an error.

#### Scenario: Failed save beside a confirmed dismissal
- **WHEN** the user clicks Save on card A, then Dismiss on card B, the dismissal succeeds and A's save then fails
- **THEN** A shows Save again with "Couldn't save.", and B stays hidden

#### Scenario: Failed removal from the saved page
- **WHEN** the user clicks Remove on a saved project and the request fails
- **THEN** the project stays listed with "Couldn't remove." and Remove can be clicked again

#### Scenario: Failed "Show more"
- **WHEN** loading the next page of hidden projects fails
- **THEN** the entries already shown stay listed, "Couldn't load more." is shown and "Show more" can be clicked again

### Requirement: Undo notice lifecycle
Each dismissal SHALL get its own undo notice: a new dismissal while a notice is shown SHALL
replace it with a notice for the new project, without the previous project's undo state (an
error or a pending restore). An undo in flight SHALL keep the notice open until it settles: a
successful undo SHALL close it, and a failed one SHALL show "Undo didn't work." and keep the
notice open for 10 seconds from the failure, so the user always learns the result. Dismissing
from the detail page SHALL return to the list only while the user is still on that detail page;
once they have gone elsewhere, the confirmed dismissal SHALL NOT navigate.

#### Scenario: Second dismissal after a failed undo
- **WHEN** the user's undo of project A fails and they dismiss project B within 10 seconds
- **THEN** the notice names B, shows no error and B's Undo is enabled

#### Scenario: Slow undo at the end of the window
- **WHEN** the user clicks Undo 9 seconds after a dismissal and the request takes 3 seconds and fails
- **THEN** the notice stays open past 10 seconds and shows "Undo didn't work."

#### Scenario: Leaving the detail page during a dismissal
- **WHEN** the user clicks Dismiss on a detail page and opens the saved-projects page before the request completes
- **THEN** the saved-projects page stays open once the dismissal is confirmed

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

### Requirement: Issues of saved projects
An entry of `GET /api/v1/saved` with a current recommendation SHALL give the recommendation's number of relevant issues. An entry that is not recommended and has the cause that it matches the profile SHALL give its relevant issues that are still open, best first, each with number, title, contribution type and address on GitHub; any other entry SHALL give none. These issues SHALL be the ones the match of the saved project found, by the same rules and up to the same number as for a recommendation. The number of database queries SHALL NOT grow with the number of entries.

The saved-projects page SHALL link the number of a recommended project to the relevant issues on its project page, and SHALL list the issues of the others on request, each linked to GitHub. Without relevant issues the entry SHALL say nothing about issues.

#### Scenario: Recommended project
- **WHEN** a saved project is recommended with 3 relevant issues
- **THEN** its entry shows "3 relevant issues", which leads to the issues on the project page

#### Scenario: Matches but is not recommended
- **WHEN** a saved project is not among the candidates, matches the profile and has 2 relevant issues
- **THEN** after the next generation its entry offers these 2 issues with links to GitHub

#### Scenario: Issue closed since
- **WHEN** one of the 2 issues is closed and removed by a refresh
- **THEN** the entry lists the other one, without waiting for a generation

#### Scenario: Saved from a search
- **WHEN** the user saves a search result with 3 relevant issues
- **THEN** the saved entry lists the same issues at once

#### Scenario: Archived project
- **WHEN** a saved project was archived after a generation that had found relevant issues
- **THEN** its entry shows no issues

### Requirement: Reason of a hidden project
`PATCH /api/v1/dismissed/{repository_id}` SHALL set the reason of a repository the requesting user has dismissed, also when it already has one, and SHALL store it with the dismissal and with its `dismissed` event, as if it had been given when dismissing. It SHALL record no further event. For a repository the user has not dismissed it SHALL answer 404; an unknown or missing reason SHALL be rejected with a 400 error; both SHALL change nothing. It SHALL require a CSRF token and answer 401 when signed out. When setting a reason fails, the interface SHALL say so next to the control, which SHALL stay usable.

#### Scenario: Counted in the report
- **WHEN** a user dismisses a recommendation and then gives the reason `inactive`
- **THEN** the feedback report counts one dismissal with the reason `inactive` and none without a reason

#### Scenario: Another user's hidden project
- **WHEN** user A sets a reason for a repository that only user B has dismissed
- **THEN** the response is 404 and nothing changes

#### Scenario: Reason replaced
- **WHEN** a user sets `too_big` for a hidden project that has the reason `inactive`
- **THEN** its entry and its `dismissed` event carry `too_big`

### Requirement: Hidden projects list
The saved-projects page SHALL show for each hidden project its name, its description when it has one, when it was hidden, a link to it on GitHub and its reason, which the user SHALL be able to add or change there without a time limit and with the keyboard. The page SHALL say that a restored project is recommended again only if it still fits.

#### Scenario: Recognize a project
- **WHEN** the user opens the hidden projects weeks after hiding one
- **THEN** the entry shows its description, the date it was hidden and a link to GitHub

#### Scenario: Reason added later
- **WHEN** the user chooses "Not my stack" for a hidden project without a reason
- **THEN** the entry shows that reason, also after a reload

### Requirement: Confirm removing a saved project
The saved-projects page SHALL ask for confirmation before it removes a project that is not currently recommended, and SHALL say that the project may not be offered for saving again. Removing a project that is recommended SHALL take one action.

#### Scenario: Not recommended
- **WHEN** the user selects Remove on a saved project that is not recommended and then cancels
- **THEN** nothing is sent and the project stays saved

#### Scenario: Recommended
- **WHEN** the user selects Remove on a saved project that is recommended
- **THEN** it is removed without a question

### Requirement: Match of saved projects
Each completed generation of recommendations SHALL compare every saved repository of the user with the profile, whether or not it is a candidate, using the same signals, scoring configuration and minimum score, and SHALL store with the saved entry its match label and reasons, or that it does not match. A saved repository that cannot be ranked (excluded by a rule or not analyzed) SHALL be stored as not compared. Saved repositories that are not candidates SHALL NOT enter the recommendations, and the recommendations, their order and labels SHALL be the same as without them. A cancelled or failed generation SHALL change no saved entry. The stored label and reasons SHALL be deleted with the entry.

#### Scenario: Saved project outside the candidates
- **WHEN** a generation runs for a user with 40 candidates and one saved project that is not a candidate
- **THEN** the recommendations contain only candidates, and the saved entry has a match label and reasons

#### Scenario: Below the last recommendation
- **WHEN** a saved candidate ranks 60th and 50 projects are recommended
- **THEN** it is not recommended, and its saved entry has its match label and reasons

#### Scenario: Profile changed
- **WHEN** the user leaves out repositories, so that nothing in their profile matches a saved project any more
- **THEN** after the next generation its entry says that it does not match the current profile

#### Scenario: Cancelled generation
- **WHEN** a generation is cancelled before it stores its result
- **THEN** the saved entries keep their stored match


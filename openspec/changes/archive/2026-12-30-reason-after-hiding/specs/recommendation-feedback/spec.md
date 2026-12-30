## MODIFIED Requirements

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

## ADDED Requirements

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

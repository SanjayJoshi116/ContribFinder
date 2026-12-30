## Context

`DismissedRepository.reason` and the `dismissed` event's `dismiss_reason` are written by `feedback.dismiss` only, and an entry that is already hidden keeps its reason. After a dismissal the recommendation is gone, so only the repository id is left to address the entry. `GET /dismissed` already returns description, address and time.

## Goals / Non-Goals

**Goals:** the question comes after the action and never stands in its way.

**Non-Goals:** removing a reason once given, free text, activity of hidden projects (needs GitHub requests for projects the user refused).

## Decisions

**D1. `PATCH /dismissed/{repository_id}` with a required `reason`,** next to the `DELETE` that exists; 204, or 404 when the user has not hidden the repository. `feedback.set_dismiss_reason` works under `lock_developer` and writes the entry and the user's latest `dismissed` event of that repository, so the feedback report sees the reason as if it had been given at once. It records no event and a new reason replaces the old one.
Alternative: accept a second `POST /dismissed/{id}`. That endpoint is limited to search results and means "hide".

**D2. The four buttons are in `DismissUndo`,** as a group named "Why did you hide it? (optional)", with the chosen one marked as pressed. The notice serves the list, the detail page's return and the search page, so all three get them. The menu, its keyboard handling and the reason parameters of the dismiss hooks are removed.

**D3. The notice keeps its rule:** 10 seconds from the dismissal, open while a request is under way, 10 seconds more after a failure. A choice does not extend it.

**D4. A select on each hidden entry has no time limit.** Ten seconds are too short for some users, above all with a keyboard or a screen reader, because the focused card has just disappeared. The menu they could use before is gone, so this is its replacement. A plain select with the four reasons, showing "No reason given" while there is none; that entry cannot be chosen.

**D5. After a change the hidden list is fetched again;** nothing optimistic.

**D6. Words.** Entry: description, "Hidden 24 December 2026". Page: "Projects you hid are never recommended again. Restore one to let it be recommended again if it still fits."

## Risks / Trade-offs

- [Reason and undo pressed shortly after each other] → Both run under the profile lock. When the undo comes first the reason answers 404, and the notice is already closing.
- [Two more clicks for users who used the menu] → One click hides, one gives the reason, as many as before.

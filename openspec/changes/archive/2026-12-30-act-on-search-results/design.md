## Context

`feedback.dismiss` and `unsave` already take a repository id; `save` takes a recommendation id. The endpoints under `/recommendations/{id}/` check ownership through the recommendation. `KeywordSearchResult` stores label, technologies and reasons as JSON and only the number of matched issues. `GET /keyword-search` already leaves out repositories the user has hidden. The issue page of the app serves only issues of recommendations.

## Goals / Non-Goals

**Goals:** a search result can be kept, refused and used.

**Non-Goals:** a project page or an issue page for search results, a history of searches, adding results to the candidate pool.

## Decisions

**D1. `POST` on the resources that exist:** `/saved/{repository_id}` and `/dismissed/{repository_id}`, next to their `DELETE`. Allowed only for a repository among the results of the user's own latest search, else 404. Stored repositories are shared by all users, so an open endpoint would let anyone find out which ones exist.

**D2. Saving copies the match.** `feedback.save_result(user, repository_id)` works under `lock_developer`, reads the result there (gone after a new search: 404) and stores its label and reasons in the fields of `saved-projects-keep-match`, with the search's start as `matched_at`. The next generation renews them. Saving twice keeps the first entry. A hidden project is refused, as for recommendations.

**D3. Hiding uses `feedback.dismiss`.** When the project is also recommended, it leaves the recommendations, as the user expects.

**D4. Events of these actions carry no recommendation, label, rank or configuration,** also when the project happens to be recommended: the user decided on the search page, not at a place in the list. The feedback report already counts such events as unattributed. `dismiss` gets a parameter for it.

**D5. Matched issues are stored as a list of ids, best first,** in `KeywordSearchResult.issue_ids`. The view loads the issues of all results with one query. An issue that was closed since is deleted from the table and disappears from the list by itself, which copied titles would not do. A relation with a rank would be a third table for at most 20 results that the next search deletes.

**D6. The result shows title and kind of each issue, linking to GitHub.** Nothing is recorded when such a link is opened, because there is no recommendation the event could belong to. Results stored before this change show the number only.

**D7. `hidden_count`** is the number of results left out because the user hid them. With it the page can say so when the list is empty. A checked project (`outcome` `match`) that is hidden afterwards is described as hidden.

**D8. No optimistic update.** The save and dismiss controls are split into the look, which both pages share, and the request. On the search page the request is followed by fetching the search, the saved and hidden lists and the recommendations again. The rollback rules of the recommendation list are the hardest part of that feature and are not needed for at most 20 cards. The undo notice is the existing one; its restore also fetches the search again.

## Risks / Trade-offs

- [The page is open while another tab starts a new search] → The action answers 404 and the control says that it did not work; nothing is stored.
- [Undo starts a generation, as for every restored project] → Same behaviour as today, a fraction of a second of background work.
- [An issue list on every result makes the page long] → Closed by default behind "3 relevant issues".

## Migration Plan

One additive JSON column with an empty default; the reverse drops it.

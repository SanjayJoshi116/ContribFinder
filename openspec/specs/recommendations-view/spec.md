# recommendations-view Specification

## Purpose

Lets a signed-in developer browse, filter and inspect their repository recommendations, each presented with why it matches and the observable facts behind it, from stored data only.
## Requirements
### Requirement: Recommendation list endpoint
The system SHALL provide `GET /api/v1/recommendations`: a paginated list of the requesting user's recommendations in rank order. Each item SHALL contain its id; the repository's full name, owner, name, description, URL, primary language, stars, topics and license; the match label; the repository's technologies, with the ones the developer has demonstrated marked as matched; the reasons (type, text, detail); the activity label; the repository size class; the contribution openness facts; the number of relevant issues; and the generation time. Items SHALL NOT contain the numeric score or rank. The endpoint SHALL be served from stored data only, with a query count that does not grow with the page size, and SHALL return 401 when signed out.

#### Scenario: Ranked list
- **WHEN** the user has 25 recommendations and requests the first page
- **THEN** they are returned best first, each with its match label, reasons and relevant issue count, and without a score

#### Scenario: Another user's recommendations
- **WHEN** user A requests the list
- **THEN** no recommendation of user B is returned

### Requirement: Recommendation filters
The list SHALL be filterable by:
- **language**: repositories with code in that language (case-insensitive);
- **framework**: repositories whose technologies include that framework or skill (catalog slug);
- **activity**: `recently_active`, `moderately_active`, `low_activity`;
- **size**: `small`, `medium`, `large`, `unknown`, from the repository's contributor count with configured thresholds (default: small under 10 contributors, medium under 100, large otherwise; unknown when the count is unknown);
- **match**: `strong`, `good`, `partial`;
- **difficulty**: `beginner`, `intermediate`, `advanced`, `unknown`: recommendations with at least one relevant issue of that estimated difficulty;
- **contribution_type**: `code`, `documentation`, `testing`, `bug_fix`, `feature`, `devops`, `design`: recommendations with at least one relevant issue of that contribution type;
- **q**: a keyword search of at most 100 characters: recommendations where every word appears, ignoring case, in the repository's full name, its description or one of its topics. Words MAY match in different places, and every character SHALL be matched literally. A blank value SHALL filter nothing.

Filters SHALL combine with AND. No filter SHALL change the order of the recommendations. An unknown filter value or a longer `q` SHALL be rejected with a 400 error.

#### Scenario: Language and activity
- **WHEN** the user requests `?language=python&activity=recently_active`
- **THEN** only recently active repositories with Python code are returned, still in rank order

#### Scenario: Difficulty
- **WHEN** the user requests `?difficulty=beginner`
- **THEN** only recommendations with at least one relevant issue estimated beginner are returned, still in rank order

#### Scenario: Contribution type
- **WHEN** the user requests `?contribution_type=documentation`
- **THEN** only recommendations with at least one relevant documentation issue are returned

#### Scenario: Invalid value
- **WHEN** the user requests `?activity=healthy`
- **THEN** the response is 400 with the standard error envelope

#### Scenario: Keyword
- **WHEN** the user requests `?q=Static parser` and one recommended repository has the topic `static-analysis` and "A fast parser" as its description
- **THEN** that repository is returned, repositories with only one of the words are not, and the results are still in rank order

#### Scenario: Keyword outside the recommendations
- **WHEN** no recommended repository contains the keyword
- **THEN** the list is empty and GitHub is not called

### Requirement: Recommendation detail endpoint
The system SHALL provide `GET /api/v1/recommendations/{id}` returning everything in a list item plus: the repository's language breakdown, a README excerpt (plain text, capped length, empty when there is no README), the contribution guideline facts (contribution guide, code of conduct, issue and pull request templates, `good first issue` and `help wanted` labels), the activity signals (days since last push, commits and merged pull requests in 90 days, contributor count, latest release date, open issues), and its relevant issues in order, each with its id, number, title, URL, canonical labels, contribution type, estimated difficulty and reasons, without a score. List items and the detail SHALL include the repository's setup facts (CI, tests, dev environment, Docker Compose), each found, not found or unknown (null). It SHALL return 404 for a recommendation that does not exist or belongs to another user.

#### Scenario: Detail
- **WHEN** the user opens one of their recommendations
- **THEN** the response includes the README excerpt, the language breakdown, the contribution guideline facts, the setup facts, the activity signals and the relevant issues

#### Scenario: Someone else's recommendation
- **WHEN** user A requests a recommendation id that belongs to user B
- **THEN** the response is 404

#### Scenario: Setup facts unknown
- **WHEN** a recommended repository has not been analyzed for setup facts yet
- **THEN** each of its setup facts is null in the list item and the detail

### Requirement: Recommendation status endpoint
The system SHALL provide `GET /api/v1/recommendations/status` with the user's latest recommendation generation job (or null), the time recommendations were last generated, the number of recommendations, and the version of the configuration that produced them.

#### Scenario: Never generated
- **WHEN** a user has never had recommendations generated
- **THEN** the status has no job, no generation time and a count of 0

### Requirement: Recommendations on the dashboard
The signed-in dashboard SHALL show the user's recommendations as cards. Each card SHALL show the repository name and owner, description, technologies (matched ones highlighted), the match label as text (Strong match, Good match, Partial match), the top reasons, the activity indicator as an observable signal (for example "Recently active", never "healthy"), the setup facts found as one short line (for example "CI · tests · dev container"; nothing when none was found or they are unknown), the number of relevant issues when there are any, and a link that opens the repository on GitHub. The dashboard SHALL offer the language, framework, activity, size, match, difficulty and contribution type filters and a keyword search box when the user has more recommendations than fit on one page (20), or when a filter is already active; it SHALL keep them in the URL and update the list without a page reload. A filter value in the URL that is not one of a control's options SHALL be shown as the selected value of that control, not as "Any", and whenever a filter is active the dashboard SHALL offer one action that clears every filter, the keyword included. The keyword SHALL be applied when the user submits it; when it matches nothing, the dashboard SHALL say that the search covers only the user's recommendations. While a new page or filter is loading, the previous results MAY stay visible but SHALL be marked as loading, and the page controls SHALL be disabled until the new page arrives. With one page or fewer and no active filter, the filters SHALL be hidden. While recommendations are being generated it SHALL say so; with none it SHALL explain why (for example discovery still running or no eligible projects). It SHALL NOT show percentages or numeric scores. A page number in the URL past the last page SHALL move to the first page instead of showing an error, and a page left empty by dismissals while earlier pages exist SHALL move to the previous page instead of saying there are no recommendations; both SHALL replace the URL, not add a history entry. Once a dismissal is confirmed, the list SHALL be reloaded, so a first page emptied by dismissals shows the recommendations that followed it. While a dismissal is still in flight, a page it emptied SHALL NOT say that there are no recommendations.

#### Scenario: Cards with reasons
- **WHEN** the user has recommendations
- **THEN** each card shows its match label, top reasons, technologies, activity indicator and a GitHub link, and no percentage

#### Scenario: Relevant issue count
- **WHEN** a recommendation has 3 relevant issues
- **THEN** its card says 3 relevant issues

#### Scenario: Few recommendations
- **WHEN** the user has 10 recommendations and no filter in the URL
- **THEN** all 10 are listed and no filter controls are shown

#### Scenario: Filter in the URL
- **WHEN** the user has more than 20 recommendations and selects the Python language filter
- **THEN** the list shows only matching recommendations and the URL contains the filter, so a reload keeps it

#### Scenario: Generating
- **WHEN** the user's recommendation generation job is active
- **THEN** the dashboard says recommendations are being prepared and updates when the job completes, without a reload

#### Scenario: Page past the end
- **WHEN** the user opens `/app?page=5` and there are 2 pages of recommendations
- **THEN** the first page is shown, the URL has no page number, and no error is shown

#### Scenario: Last card on a page dismissed
- **WHEN** the user is on page 2, which holds one recommendation, and dismisses it
- **THEN** page 1 is shown, with the Undo notice still visible

#### Scenario: First page emptied by dismissals
- **WHEN** the user has 30 recommendations and dismisses all 20 cards on page 1
- **THEN** once the dismissals are confirmed, page 1 shows the remaining 10 recommendations, not a message that there are none

#### Scenario: Filter value outside the options
- **WHEN** the user opens `/app?language=ruby` and Ruby is not one of the language options
- **THEN** the language control shows "ruby" as selected, and Clear filters removes it from the URL and shows the unfiltered list

#### Scenario: Invalid filter value
- **WHEN** the user opens `/app?match=foo`
- **THEN** the dashboard says the filters are not valid and offers Clear filters, which restores the unfiltered list

#### Scenario: Next page loading
- **WHEN** the user clicks Next on page 1
- **THEN** until page 2 arrives the shown results are marked as loading and Previous and Next are disabled, so a second click cannot skip a page

#### Scenario: Setup line on a card
- **WHEN** a recommended repository has CI and tests found, no dev environment and no Docker Compose found
- **THEN** its card shows "CI · tests" and does not mention the facts not found

#### Scenario: No setup line
- **WHEN** a recommended repository's setup facts are all not found, or all unknown
- **THEN** its card shows no setup line

#### Scenario: Keyword search
- **WHEN** the user has more than 20 recommendations, is on page 2, types "parser" in the search box and submits it
- **THEN** the first page of matching recommendations is shown and the URL contains the keyword, so a reload keeps it

#### Scenario: Keyword without a match
- **WHEN** the submitted keyword matches no recommendation
- **THEN** the dashboard says that no recommended project matches, that only the user's recommendations are searched, and offers Clear filters

### Requirement: Repository detail page
Selecting a recommendation SHALL open a repository detail page with: an overview (name, owner, description, stars, license, GitHub link), why it matches (all reasons), technologies, topics, activity signals, contribution guidelines, setup facts, the README excerpt, and its relevant issues, each showing title, contribution type, estimated difficulty and its top reason and linking to the issue detail page. Each setup fact SHALL read "Found", "Not found" or "Not available" (unknown), never "No", because detection only looks at the repository root. Content that comes directly from GitHub SHALL be visually distinguishable from ContribFinder's analysis. A missing README, unknown signal or absence of relevant issues SHALL be shown as unavailable, not as an error. Each language's share SHALL be given as text (a whole percentage, "under 1%" for a smaller share), not only as a bar. The way back to the recommendations SHALL return to the list page and filters the detail page was opened from, and to the unfiltered first page when it was opened directly. Following a card's relevant-issue count SHALL open the page scrolled to its relevant issues, with keyboard focus on that section once it has loaded; the scroll SHALL NOT animate when the user prefers reduced motion. A detail URL whose id is not a positive integer SHALL say that the link does not point to a recommendation and offer the way back to the dashboard, without requesting anything.

#### Scenario: Detail page
- **WHEN** the user opens a recommendation
- **THEN** the page shows why it matches, its technologies, topics, activity signals, contribution guidelines, setup facts, README excerpt and relevant issues, with a link to GitHub

#### Scenario: No README
- **WHEN** the repository has no README
- **THEN** the README section says none is available and the rest of the page renders

#### Scenario: No relevant issues
- **WHEN** the recommendation has no relevant issues
- **THEN** the relevant issues section says none were found for the developer and the rest of the page renders

#### Scenario: Relevant issues link
- **WHEN** the user follows "3 relevant issues" on a card
- **THEN** after the page loads, the relevant issues section is in view and has keyboard focus

#### Scenario: Invalid id
- **WHEN** the user opens `/app/recommendations/abc` or `/app/recommendations/0`
- **THEN** the page says the link does not point to a recommendation, links back to the dashboard, and never shows "Loading…" indefinitely

#### Scenario: Setup facts on the detail page
- **WHEN** the repository has tests found, CI not found and its dev environment and Docker Compose facts unknown
- **THEN** the Setup group reads tests "Found", CI "Not found", dev environment "Not available" and Docker Compose "Not available"

#### Scenario: Language shares as text
- **WHEN** a repository's code is 52% Python, 47.6% Shell and 0.4% Dockerfile
- **THEN** the languages read "Python 52%", "Shell 48%" and "Dockerfile under 1%"

#### Scenario: Back keeps the list's filters
- **WHEN** the user filters by language Rust, goes to page 3, opens a recommendation and follows the way back
- **THEN** page 3 of the Rust-filtered list is shown

### Requirement: New recommendations marked
List items and the detail of a recommendation SHALL carry `is_new`: true when the recommendation entered the
user's list at or after the start of their last completed sync, and a recommendation generation of the user had
already completed before that sync started. Otherwise it SHALL be false, also when it is not known when the
recommendation entered the list. A recommendation that stays in the list over later generations SHALL keep the
time it entered. A recommendation that left the list and comes back SHALL count as entering again,
except that a recommendation whose repository the user has hidden and restored SHALL NOT be marked as new.

The card and the detail page SHALL show a new recommendation with the word "New". The mark SHALL NOT change the
order of the recommendations or the match label.

#### Scenario: New after a refresh
- **WHEN** a user with recommendations refreshes, and the generation that follows adds two projects and keeps the others
- **THEN** the two have `is_new: true` and show "New", and the others do not

#### Scenario: First run
- **WHEN** a user's first sync, discovery and generation have completed
- **THEN** no recommendation is marked as new

#### Scenario: Added between two syncs
- **WHEN** a background generation adds a project a day after the last sync
- **THEN** the project is marked as new until the next sync completes

#### Scenario: Hidden and restored
- **WHEN** the user hides a project that has been in the list for weeks and chooses Undo
- **THEN** it comes back without the mark

#### Scenario: Next refresh
- **WHEN** the user refreshes again and a project marked as new stays in the list
- **THEN** it is no longer marked once that sync has completed

#### Scenario: From before this was recorded
- **WHEN** a recommendation was stored before the time was recorded
- **THEN** it is not marked as new

### Requirement: Past contributions shown
List items and the detail of a recommendation, and the entries of the saved list, SHALL carry `contributed`: true
when a merged pull request or a public push of the user to that repository is stored, otherwise false. Only the
user's own contributions SHALL count.

The recommendation card, the detail page and the saved list SHALL say in words that the user contributed to the
project before. They SHALL say nothing when `contributed` is false: contributions can be missing from the stored
data. The fact SHALL NOT change which projects are recommended, their order or their match label.

#### Scenario: Merged pull requests
- **WHEN** a recommended project has 4 stored merged pull requests of the user
- **THEN** its list item and its detail have `contributed: true`, and the card and the detail page say "You contributed here before"

#### Scenario: Pushes only
- **WHEN** the user's only stored contribution to a recommended project is a public push
- **THEN** `contributed` is true

#### Scenario: Saved project
- **WHEN** the user saved a project they contributed to, and it is no longer recommended
- **THEN** its entry in the saved list says that they contributed before

#### Scenario: No stored contribution
- **WHEN** nothing is stored about contributions of the user to a project, or what is stored counts neither a merged pull request nor a push
- **THEN** `contributed` is false and the pages say nothing about it

#### Scenario: Another user's contribution
- **WHEN** another user contributed to a project recommended to this user
- **THEN** `contributed` is false for this user

#### Scenario: Order unchanged
- **WHEN** a recommended project gets its first stored contribution and nothing else changes
- **THEN** its place in the list and its match label stay the same

### Requirement: Filter values from the user's profile
The language and framework filters on the dashboard SHALL offer the user's own languages (those among their skills, by amount of code) and frameworks (by strength of evidence) first, up to 8 each, followed by a fixed list of common ones. No value SHALL be offered twice. When the profile's languages or skills are not available, the fixed list SHALL be offered alone.

#### Scenario: Own stack first
- **WHEN** a user whose code is mostly Ruby and who uses Rails opens the filters
- **THEN** Ruby is the first language offered and Rails the first framework, before the common ones

#### Scenario: Language without a filter
- **WHEN** most of the user's code is Jupyter Notebook, which is no skill of the catalog
- **THEN** the language filter does not offer it

#### Scenario: No duplicates
- **WHEN** Python is among the user's languages and in the fixed list
- **THEN** it is offered once, among the user's own

#### Scenario: Skills not loaded
- **WHEN** the user's skills could not be loaded
- **THEN** the framework filter offers the fixed list and works

### Requirement: From a skill to matching projects
An opened framework skill, and an opened language skill that is among the user's languages by code, SHALL link to the user's recommendations filtered by it. The link SHALL replace other filters and return to the first page, and the filtered list SHALL come into view.

#### Scenario: Framework link
- **WHEN** the user opens Django among their skills and follows the link
- **THEN** the recommendations that use Django are shown, and the framework filter shows Django as selected

#### Scenario: Skill without a filter
- **WHEN** the user opens PostgreSQL among their skills
- **THEN** no such link is offered

### Requirement: Note on the language of the issues
Each recommendation, in the list and in the detail, SHALL include the stored language or script of the repository's issues, empty when there is none. When there is one, the card and the repository detail page SHALL say so in words, for example "Many issues are written in Chinese", or "Many issues are written in Cyrillic script" when only the script is known. Without one they SHALL say nothing, and SHALL NOT claim that the issues are in English.

#### Scenario: Chinese issues
- **WHEN** a recommended repository's stored value is Chinese
- **THEN** its card and its detail page say "Many issues are written in Chinese"

#### Scenario: No value
- **WHEN** a recommended repository has no stored value
- **THEN** neither page mentions a language

### Requirement: Open pull request note in the relevant issues
Each relevant issue of the recommendation detail endpoint SHALL include the time the newest such pull request was last updated, or null when none was seen. The repository detail page SHALL show the same note as the issue detail page next to such an issue. The order and number of relevant issues SHALL NOT depend on it.

#### Scenario: One of three issues is mentioned
- **WHEN** a recommendation has three relevant issues and an open pull request mentions the first
- **THEN** the page shows the note at the first issue only, and the issues keep their order

### Requirement: Occasional contributors on the detail page
The activity signals of the recommendation detail endpoint SHALL include the count of occasional contributors with a merged pull request in 90 days, and whether the sample it comes from was cut off. The repository detail page SHALL show the count as a fact, with "at least" when the sample was cut off, and "Not available" when it is unknown. With a cut-off sample and a count of 0 the page SHALL say "None seen". It SHALL NOT describe the project as open or friendly, or its contributors as new.

#### Scenario: Cut-off sample
- **WHEN** the count is 7 and the sample was cut off
- **THEN** the fact reads "At least 7 people"

#### Scenario: Complete sample without any
- **WHEN** the count is 0 and the sample was complete
- **THEN** the fact reads "None"

#### Scenario: Older snapshot
- **WHEN** the latest snapshot was taken before the count existed
- **THEN** the fact reads "Not available"

### Requirement: Offer note in the relevant issues
The list of relevant issues SHALL show the offer and its date for each issue with one, with the same words as the issue page.

#### Scenario: One of five
- **WHEN** a recommendation has five relevant issues and one has an offer
- **THEN** exactly that one shows the note


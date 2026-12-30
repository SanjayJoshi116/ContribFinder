## MODIFIED Requirements

### Requirement: Recommendations on the dashboard
The signed-in dashboard SHALL show the user's recommendations as cards. Each card SHALL show the repository name and owner, description, technologies (matched ones highlighted), the match label as text (Strong match, Good match, Partial match), up to three reasons (see "Reasons on a card"), the activity indicator as an observable signal (for example "Recently active", never "healthy"), the setup facts found as one short line (for example "CI · tests · dev container"; nothing when none was found or they are unknown), the number of relevant issues when there are any, stated once and linked to them, and a link that opens the repository on GitHub. The dashboard SHALL offer the language, framework, activity, size, match, difficulty and contribution type filters and a keyword search box when the user has more recommendations than fit on one page (20), or when a filter is already active; it SHALL keep them in the URL and update the list without a page reload. A filter value in the URL that is not one of a control's options SHALL be shown as the selected value of that control, not as "Any", and whenever a filter is active the dashboard SHALL offer one action that clears every filter, the keyword included. The keyword SHALL be applied when the user submits it; when it matches nothing, the dashboard SHALL say that the search covers only the user's recommendations. While a new page or filter is loading, the previous results MAY stay visible but SHALL be marked as loading, and the page controls SHALL be disabled until the new page arrives. With one page or fewer and no active filter, the filters SHALL be hidden. While recommendations are being generated it SHALL say so; with none it SHALL explain why (for example discovery still running or no eligible projects). It SHALL NOT show percentages or numeric scores. A page number in the URL past the last page SHALL move to the first page instead of showing an error, and a page left empty by dismissals while earlier pages exist SHALL move to the previous page instead of saying there are no recommendations; both SHALL replace the URL, not add a history entry. Once a dismissal is confirmed, the list SHALL be reloaded, so a first page emptied by dismissals shows the recommendations that followed it. While a dismissal is still in flight, a page it emptied SHALL NOT say that there are no recommendations.

#### Scenario: Cards with reasons
- **WHEN** the user has recommendations
- **THEN** each card shows its match label, up to three reasons, technologies, activity indicator and a GitHub link, and no percentage

#### Scenario: Relevant issue count
- **WHEN** a recommendation has 3 relevant issues
- **THEN** its card gives the number 3 once, in a link to the relevant issues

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

## ADDED Requirements

### Requirement: Reasons on a card
A recommendation card SHALL show up to three of the recommendation's reasons, chosen so that they say different things: first the reason with the highest contribution among skill, language, framework and interest; then the reason about matching issues; then interest, framework and openness, in this order, as far as they exist. When fewer than three are found, the other reasons SHALL fill up in the order of their contribution. No reason SHALL be shown twice. The reason about matching issues SHALL link to the relevant issues; without that reason the number of relevant issues SHALL be shown as a link of its own when there are any. Results of a keyword search and the matches of the sample page SHALL choose their reasons in the same way, without that link. The project page SHALL keep showing all reasons in the order of their contribution.

#### Scenario: Project with matching issues
- **WHEN** a recommendation has, by contribution, the reasons skill, language, activity, interest and matching issues
- **THEN** its card shows skill, matching issues and interest, in this order

#### Scenario: No matching issues
- **WHEN** a recommendation has the reasons skill, language, activity and openness, and no relevant issue
- **THEN** its card shows skill, openness and language, and no number of issues

#### Scenario: Only what is there
- **WHEN** a recommendation has the reasons skill and activity only
- **THEN** its card shows these two

#### Scenario: Issues without a weight
- **WHEN** a recommendation has 3 relevant issues but the configuration gives issues no weight, so there is no reason about them
- **THEN** the card shows "3 relevant issues" as a link

#### Scenario: Project page
- **WHEN** the user opens the project page of a recommendation with five reasons
- **THEN** all five are shown, highest contribution first

## MODIFIED Requirements

### Requirement: Repository detail page
Selecting a recommendation SHALL open a repository detail page with: an overview (name, owner, description, stars, license, GitHub link), why it matches (all reasons), technologies, topics, activity signals, contribution guidelines, setup facts, the README excerpt, and its relevant issues, each showing title, contribution type, its difficulty when one was estimated (nothing in its place otherwise) and its top reason and linking to the issue detail page. Each setup fact SHALL read "Found", "Not found" or "Not available" (unknown), never "No", because detection only looks at the repository root. Content that comes directly from GitHub SHALL be visually distinguishable from ContribFinder's analysis. A missing README, unknown signal or absence of relevant issues SHALL be shown as unavailable, not as an error. Each language's share SHALL be given as text (a whole percentage, "under 1%" for a smaller share), not only as a bar. The way back to the recommendations SHALL return to the list page and filters the detail page was opened from, and to the unfiltered first page when it was opened directly. Following a card's relevant-issue count SHALL open the page scrolled to its relevant issues, with keyboard focus on that section once it has loaded; the scroll SHALL NOT animate when the user prefers reduced motion. A detail URL whose id is not a positive integer SHALL say that the link does not point to a recommendation and offer the way back to the dashboard, without requesting anything.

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

#### Scenario: Issue without an estimate
- **WHEN** a relevant issue's difficulty is `unknown`
- **THEN** its entry in the list shows no difficulty

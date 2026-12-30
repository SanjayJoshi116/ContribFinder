## ADDED Requirements

### Requirement: Markup languages in reason texts
The text of a `skill` reason, and the further languages a `language` reason names after the main one, SHALL leave out HTML and CSS when at least one other technology is named. A technology the developer wants to learn SHALL always be named. The reason's detail SHALL still list every technology the signal used, and the score SHALL NOT depend on the text.

#### Scenario: HTML next to others
- **WHEN** a repository shares Python, Django and HTML with the developer's profile
- **THEN** the `skill` reason names Python and Django, and its detail lists all three

#### Scenario: Only markup shared
- **WHEN** a repository shares only HTML and CSS with the developer's profile
- **THEN** the `skill` reason names HTML and CSS

#### Scenario: Markup as a goal
- **WHEN** the developer wants to learn CSS and a repository uses Python, which they know, and CSS
- **THEN** the `skill` reason names Python and says that they want to learn CSS

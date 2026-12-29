## ADDED Requirements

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

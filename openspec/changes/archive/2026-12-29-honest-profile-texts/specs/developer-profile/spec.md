## ADDED Requirements

### Requirement: Age of a skill
A skill on the profile page whose newest evidence is more than a year old SHALL say in which year it was last seen. README mentions SHALL NOT count as evidence here, because their date is only that of the sync. A skill without any other dated evidence SHALL say nothing about its age.

#### Scenario: Old skill
- **WHEN** the newest repository evidence for PHP is from March 2023 and it is now December 2026
- **THEN** the skill says that it was last seen in 2023

#### Scenario: Current skill
- **WHEN** the newest evidence for Python is two months old
- **THEN** nothing is said about its age

#### Scenario: Known only from the README
- **WHEN** the only evidence for Go is the profile README
- **THEN** nothing is said about its age

## MODIFIED Requirements

### Requirement: Summary from computed signals
The profile summary SHALL be generated from templates filled only with computed signals: top languages, highest-confidence skills and top interests. A language, framework or library SHALL be named only when its confidence reaches the limit for a well-evidenced skill; a sentence without such a skill SHALL be left out. It SHALL NOT contain claims that no signal supports. When there are not enough signals, the summary SHALL say that too little public activity was found.

#### Scenario: Summary content
- **WHEN** the top languages are Python and TypeScript, the top frameworks Django and React, and the top interest developer tooling
- **THEN** the summary mentions those and nothing else about the developer's skills

#### Scenario: Sparse account
- **WHEN** the user has no owned non-fork repositories, no README and no contributions
- **THEN** the summary states that little public activity was found, and the profile has no skills

#### Scenario: Weak evidence is not a habit
- **WHEN** the user's only framework evidence is the topic `django` on one repository
- **THEN** the summary does not say that they use Django

#### Scenario: Only weak skills
- **WHEN** no language, framework or library of the user is well evidenced
- **THEN** the summary states that little public activity was found

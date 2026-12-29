## Purpose

Lets developers name technologies they want to learn, and finds and explains matching projects without presenting a wish as demonstrated skill.

## ADDED Requirements

### Requirement: Setting learning goals
A signed-in user with an analyzed profile SHALL be able to name up to three skills of the catalog as learning goals, and to change or remove them. Goals SHALL survive later analyses and syncs, and SHALL be deleted with the user's GitHub data. They SHALL NOT appear among the user's skills, in the summary or in the experience level. The privacy page SHALL say that they are stored.

#### Scenario: Goal set
- **WHEN** the user names Rust as a learning goal
- **THEN** the profile returns Rust as a goal, and their skills are unchanged

#### Scenario: Kept over a sync
- **WHEN** a user with the goal Rust refreshes their data
- **THEN** Rust is still their goal

#### Scenario: Deleted with the data
- **WHEN** the user deletes their GitHub data
- **THEN** no goal is stored for them

### Requirement: Learning goals API
The profile API SHALL return the user's goals with their names. The system SHALL accept the complete list in one request (`PUT /api/v1/profile/goals`, CSRF-protected). More than three goals, or a skill that is not in the catalog, SHALL be rejected with HTTP 400 and change nothing; a user without an analyzed profile SHALL get HTTP 404 with error code `not_analyzed`. A changed list SHALL start one discovery, followed by new recommendations, and SHALL take effect also when a discovery is already running. An unchanged list SHALL start nothing. The system SHALL provide the skill catalog (name, identifier, category) to signed-in users.

#### Scenario: Too many goals
- **WHEN** the user sends four goals
- **THEN** the response is 400 and the stored goals are unchanged

#### Scenario: Search fails
- **WHEN** the user removes a goal and the discovery it starts fails
- **THEN** the stored projects are ranked again without the goal

#### Scenario: Changed during a discovery
- **WHEN** the user changes a goal while a discovery is running
- **THEN** a discovery that searches for the new goal runs afterwards, without another request by the user

### Requirement: Searches for learning goals
Discovery SHALL also search for the user's goals, within the configured search budget and star bands: a goal that is a language through language search, any other goal through skill search. Goals and the user's own skills SHALL take turns in each strategy, starting with the strongest own skill, so a goal SHALL NOT push out the strongest own language. Without goals the planned searches SHALL be the same as before.

#### Scenario: Language goal
- **WHEN** the user's strongest languages are Python and SQL, their goal is Rust, and language search has room for two queries
- **THEN** the queries search Python and Rust

#### Scenario: Goal known only from the README
- **WHEN** the user's only evidence for Rust is a README mention and Rust is a goal
- **THEN** a search for Rust is planned

#### Scenario: No goals
- **WHEN** the user has no goals
- **THEN** the planned searches are the same as without this capability

### Requirement: Ranking with learning goals
In the skill, language and framework signals a goal SHALL count with a configured strength (default 0.40), unless the user has shown the skill more strongly. Issue matching and the marks for technologies in the user's profile SHALL use only shown skills. Without goals every score SHALL be the same as before.

#### Scenario: Project in the goal's language
- **WHEN** a Python developer with the goal Rust has a candidate written in Rust
- **THEN** its language match is above 0, and lower than that of an equal project written in Python

#### Scenario: Skill already shown
- **WHEN** the user's confidence in Rust is 0.70 and Rust is also a goal
- **THEN** Rust counts with 0.70, and the reason describes it as a language they use

#### Scenario: No goals
- **WHEN** the benchmark is evaluated
- **THEN** its results are the same as without this capability

### Requirement: Reasons with learning goals
A reason that rests on a goal SHALL say that the user wants to learn the technology, and SHALL NOT say or suggest that they know or use it. Technologies the user has shown and goals SHALL be named separately in the same reason. The reason's detail SHALL mark which items rest on a goal.

#### Scenario: Goal only
- **WHEN** a recommendation's language match rests only on the goal Rust
- **THEN** its language reason says that the project is written in Rust, which the user wants to learn

#### Scenario: Skill and goal
- **WHEN** a recommendation uses Python, which the user has shown, and Rust, a goal
- **THEN** the skill reason names Python as shared with the profile and Rust as something the user wants to learn

### Requirement: Learning goals on the profile page
The profile page SHALL show the user's goals and let them add, remove and save goals from the catalog, and SHALL say what goals do. When saving fails, it SHALL say so and keep the draft.

#### Scenario: Adding a goal
- **WHEN** the user adds Rust and saves
- **THEN** Rust is shown as a goal, and the page says that new projects are being looked for

#### Scenario: Limit reached
- **WHEN** the user has three goals
- **THEN** the page does not offer to add a fourth and says why

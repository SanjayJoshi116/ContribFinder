## ADDED Requirements

### Requirement: Blind project sheet
A management command SHALL write a blind judging sheet (CSV) of projects from two groups for one user, and a separate key naming the group of each. It SHALL offer two comparisons:
- stored projects: the already analyzed projects a discovery would add for the user, against candidates of the user's pool that another source found, both only from projects that can be recommended;
- star ceilings: what the searches with a lowered star ceiling find, against what the same searches find with the full one, both filtered as a discovery filters.

Each group SHALL give up to 20 projects unless another number is asked for, chosen at random with a fixed seed except for the stored projects, which are the best ones. A project in both groups SHALL be left out. Rows SHALL be in random order and SHALL hold the same facts for both groups: name, link, description, main language, topics, an empty grade and an empty note. The sheet SHALL NOT show the group, a score, a rank, a label or a reason.

Given the graded sheet and its key, the command SHALL print per group the graded projects and the share graded 1 or 2, the difference with a 95% interval, and whether it is better, worse or cannot be told, as for issues. The command SHALL NOT change the pool, recommendations or stored projects. Only the comparison of star ceilings SHALL call GitHub, with the user's own access; when a search fails or is incomplete it SHALL write no sheet and say why.

#### Scenario: Stored projects
- **WHEN** the sheet for stored projects is written for a user with 40 candidates
- **THEN** it holds up to 20 projects of each group in random order, no stored row changes and GitHub is not asked

#### Scenario: Star ceilings
- **WHEN** the sheet for star ceilings is written
- **THEN** only the searches whose ceiling is lowered are asked, each with both ceilings, and the pool is unchanged

#### Scenario: Group not visible
- **WHEN** one group holds projects that were never analyzed
- **THEN** no column of the sheet differs between the groups by being empty for that reason

#### Scenario: Incomplete search
- **WHEN** GitHub answers one search only in part
- **THEN** the command ends with an error, and no sheet and no key is written

#### Scenario: Graded sheet
- **WHEN** the owner evaluates a graded sheet
- **THEN** the command prints both shares, the interval of their difference and the answer

#### Scenario: One group empty
- **WHEN** no stored project would be added
- **THEN** the command says so and writes no sheet

## MODIFIED Requirements

### Requirement: Issue relevance
For each recommendation, the system SHALL score the repository's eligible issues for the developer from 0.0 to 1.0 using: technology match (the issue's technologies the developer has demonstrated, weighted by confidence; for an issue that mentions no technology and is labeled `good_first_issue` or `help_wanted`, the developer's confidence in the repository's main language, the one with the most code, HTML and CSS left out), difficulty fit (the issue's difficulty against the developer's internal experience level, from a configured table, with `unknown` difficulty given a configured neutral value), and approachability (`good_first_issue` and `help_wanted` labels). The weights and table SHALL belong to the active scoring configuration. An issue SHALL be relevant only when its score reaches the configured minimum and its technology match or its approachability adds to its score; a part whose weight is 0 adds nothing, so it neither makes an issue relevant nor counts the issue as mentioning the developer's technologies. An issue matched through the main language SHALL NOT count as mentioning the developer's technologies either. An unlabeled issue that mentions no technology SHALL have no technology match. The system SHALL keep the best relevant issues per recommendation, up to a configured number (default 5), ranked by score, then most recently updated. Scoring SHALL use stored data only and SHALL be deterministic.

#### Scenario: Matching issue kept
- **WHEN** a recommended Django repository has an eligible beginner issue mentioning Django and the developer has Django skills
- **THEN** the issue is among the recommendation's relevant issues

#### Scenario: Unrelated issue
- **WHEN** an eligible issue mentions none of the developer's technologies and has no approachability label
- **THEN** it is not a relevant issue

#### Scenario: Part with weight 0
- **WHEN** the configuration's issue technology weight is 0 and an eligible issue mentions the developer's technologies but has no approachability label
- **THEN** it is not a relevant issue

#### Scenario: Cap
- **WHEN** a recommendation has 12 relevant issues and the cap is 5
- **THEN** only the 5 best are kept

#### Scenario: Labeled issue without a technology
- **WHEN** an eligible issue labeled `good first issue` mentions no technology, its repository's main language is Python, and the developer has demonstrated Python with high confidence
- **THEN** it is a relevant issue

#### Scenario: Main language the developer does not use
- **WHEN** the same issue is in a repository whose main language is Rust, which the developer has not demonstrated
- **THEN** its technology match is 0

#### Scenario: More markup than code
- **WHEN** the same issue is in a repository with 2 MB of HTML and 1 MB of Python
- **THEN** its main language is Python

#### Scenario: Only markup
- **WHEN** the same issue is in a repository with only HTML and CSS
- **THEN** its technology match is 0

#### Scenario: Unlabeled issue without a technology
- **WHEN** an eligible issue in the Python repository mentions no technology and has no approachability label
- **THEN** it is not a relevant issue

#### Scenario: Labeled issue about another technology
- **WHEN** an issue labeled `help wanted` in the Python repository mentions only Kubernetes, which the developer has not demonstrated
- **THEN** the main language does not count for it

### Requirement: Issue reasons
Every relevant issue SHALL have reasons generated only from the signals that scored it: the matched technologies, the project's main language when it was matched instead, the difficulty and how it fits, and the approachability labels. The reason for the main language SHALL name it as the project's language and SHALL NOT say that the issue mentions it. A signal with value 0, or whose weight is 0, SHALL produce no reason. An issue of `unknown` difficulty whose difficulty fit is above 0 SHALL have a reason saying its difficulty was not estimated. Reason texts SHALL use words, never percentages, and SHALL describe difficulty as an estimate.

#### Scenario: Reasons
- **WHEN** an issue matched Django, is estimated beginner for a beginner developer, and is labeled `good first issue`
- **THEN** its reasons name Django, the estimated beginner difficulty, and the `good first issue` label

#### Scenario: Unknown difficulty
- **WHEN** a relevant issue's difficulty is `unknown` and the configured neutral difficulty fit for the developer's level is above 0
- **THEN** its reasons include one saying the difficulty was not estimated, and no reason names a difficulty level

#### Scenario: Main language reason
- **WHEN** a labeled issue without a technology was matched through its repository's main language Python
- **THEN** its reasons include "The project's main language is Python, which you use" and none says that the issue mentions Python

## MODIFIED Requirements

### Requirement: Discovery provenance
For every candidate the system SHALL record each way it was discovered: the source (`language_search`, `topic_search`, `skill_search`, `interest_search`, `similar_repo` or `previously_interacted`), the query text for search sources, the result's rank within that query, and when that source first and last found it. The recorded query text SHALL NOT include the star band or the other request qualifiers: a query run in several bands is one query. A repository found by several sources or queries SHALL be one candidate with several discovery records. The candidate SHALL record when it was first discovered and when a discovery run last found it. Once a run has searched and collected interactions, discovery records of the developer that this run did not find again SHALL be removed, so a rank from a query that no longer finds the repository never orders the pool; the candidate itself stays until its retention period ends. A run that made no search (no query qualified) SHALL remove no records, and the records of a query that GitHub rejected in this run, or answered with results marked as incomplete, SHALL be kept. When one query finds a repository in two bands in the same run, its record SHALL keep the better rank, also when the run was retried between the two requests: a record counts as found by this run when it was last found at or after the run's search started.

#### Scenario: Found by two strategies
- **WHEN** `encode/httpx` is returned by the Python language search at rank 4 and by the developer-tooling interest search at rank 12
- **THEN** the developer has one candidate for `encode/httpx` with two discovery records, holding those sources, queries and ranks

#### Scenario: Rediscovered later
- **WHEN** a later run finds an existing candidate again through the same query
- **THEN** the candidate's last-found time is updated, and no duplicate candidate or discovery record is created

#### Scenario: Repository crosses a band
- **WHEN** a repository was found at rank 1 by the Python language search in the 20–999 band, and a later run finds it at rank 28 by the same search in the 1000+ band
- **THEN** the candidate has one discovery record for that search, with rank 28, and its query text has no star qualifier

#### Scenario: Better rank kept across a retry
- **WHEN** a run finds a repository at rank 2 by the Django skill search in the 20–999 band, is retried after a rate limit, and its next attempt finds the repository at rank 25 by the same search in the 1000+ band
- **THEN** the discovery record for that search keeps rank 2

#### Scenario: Rejected query keeps its records
- **WHEN** a candidate was found at rank 3 by the Python language search, and in the next run GitHub rejects that query as invalid
- **THEN** the candidate keeps that record and rank

#### Scenario: Query no longer finds the repository
- **WHEN** a candidate was found at rank 1 by an interest search, and the next run's interest search no longer returns it while a language search finds it at rank 20
- **THEN** after that run the candidate has only the language search record, ranked 20

#### Scenario: Partly answered query keeps its records
- **WHEN** a candidate was found at rank 3 by the Python language search, and in the next run GitHub marks that query's results as incomplete and the repository is not among them
- **THEN** the results are used, and the candidate keeps that record and rank

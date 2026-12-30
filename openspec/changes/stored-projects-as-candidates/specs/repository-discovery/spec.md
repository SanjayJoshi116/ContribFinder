## MODIFIED Requirements

### Requirement: Discovery provenance
For every candidate the system SHALL record each way it was discovered: the source (`language_search`, `topic_search`, `skill_search`, `interest_search`, `similar_repo`, `stored_match` or `previously_interacted`), the query text for search sources, the result's rank within that query (for `stored_match`, its place among the stored repositories), and when that source first and last found it. The recorded query text SHALL NOT include the star band or the other request qualifiers: a query run in several bands is one query. A repository found by several sources or queries SHALL be one candidate with several discovery records. The candidate SHALL record when it was first discovered and when a discovery run last found it. Once a run has searched and collected interactions, discovery records of the developer that this run did not find again SHALL be removed, so a rank from a query that no longer finds the repository never orders the pool; the candidate itself stays until its retention period ends. A run that made no search (no query qualified) SHALL remove no records, and the records of a query that GitHub rejected in this run, or answered with results marked as incomplete, SHALL be kept. When one query finds a repository in two bands in the same run, its record SHALL keep the better rank, also when the run was retried between the two requests: a record counts as found by this run when it was last found at or after the run's search started.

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

## ADDED Requirements

### Requirement: Stored repositories as candidates
After a run has searched and collected interactions, and before it removes old records and applies the size cap, the system SHALL rank the stored, analyzed repositories that are not yet in the developer's pool, with the active scoring configuration and its minimum score, and SHALL add the best ones as candidates with the source `stored_match`, up to a configured number per run (default 10; 0 turns it off). Candidates already in the pool that no other source has a record for, because only this source found them or no search finds them any more, SHALL be ranked again with them and count towards the number.

Only repositories that pass the pre-filters of repository discovery, are eligible, have a star count inside a configured band and were not dismissed by the developer SHALL be considered; when there are more than a fixed number of them, the most recently pushed. The step SHALL make no GitHub request, SHALL use no information about other users, and SHALL NOT run when the run planned no search. A failure of this ranking for want of a usable scoring configuration SHALL NOT fail the discovery.

#### Scenario: Good stored project
- **WHEN** an earlier run of another developer left an analyzed project that ranks first for this developer and is not in their pool
- **THEN** it becomes a candidate with the source `stored_match` and rank 1, without a GitHub search

#### Scenario: Limit
- **WHEN** 77 stored projects reach the minimum score and the number is 10
- **THEN** the 10 best are added

#### Scenario: Next run
- **WHEN** a candidate found only as `stored_match` still ranks among the best in the next run
- **THEN** it stays with its new rank, and one that no longer does loses its record

#### Scenario: Place won back
- **WHEN** a candidate lost its `stored_match` record in one run because better projects took the places, and ranks among the best in the next
- **THEN** it gets a `stored_match` record again

#### Scenario: Found by a search too
- **WHEN** a search of this run already found a stored project
- **THEN** it does not take one of the 10 places

#### Scenario: Dismissed, own or archived
- **WHEN** a stored project was dismissed by the developer, belongs to them or is archived
- **THEN** it is not added

#### Scenario: No search planned
- **WHEN** the developer's profile gives no query
- **THEN** no stored project is added

#### Scenario: Old data
- **WHEN** an added project's data is stale
- **THEN** it is analyzed in the same run if the cap of analyses allows it, and ranked with whatever is stored otherwise

## MODIFIED Requirements

### Requirement: Search queries from the developer profile
The system SHALL generate GitHub repository search queries from the developer's stored profile, using these strategies:
- **language search**: the developer's top language skills;
- **skill search**: their top non-language skills that have a GitHub topic (frameworks, libraries, databases, tools);
- **interest search**: their detected interests, through each interest's topics, without the interests that are not used for matching (see `interest-detection`);
- **topic search**: the topics that recur across their own non-fork repositories and are not already covered by a skill or interest query that is planned within the budget. A skill or interest query the budget leaves out SHALL NOT keep its topic out of topic search. A topic of an interest that is not used for matching SHALL NOT be searched.

Skills whose only evidence is a README mention SHALL NOT generate queries. Each query SHALL be run once per configured star band, so that every query returns both smaller and established projects; the lowest band's lower bound is the minimum number of stars. When the bands are not configured, they SHALL derive from the minimum number of stars: from the minimum to 999 and 1000 or more (default 20 to 999 and 1000 or more), or a single open-ended band from the minimum when the minimum is 1000 or more, so that changing only the minimum never stops the application. The number of search requests per run (one query in one band) SHALL NOT exceed a configured budget (default 20), split across strategies by configured shares. When the shares do not divide the budget exactly, each strategy SHALL first get the whole part of its share, and the slots left over SHALL go one each to the strategies with the largest fractional parts, ties broken in strategy order (language, skill, interest, topic). A query SHALL be planned in all bands or not at all, and budget a strategy cannot use SHALL pass to the next strategy. A budget that is not a multiple of the number of bands SHALL produce a configuration warning naming the requests it leaves unused. Every request SHALL restrict results to public, non-archived, non-fork repositories that were pushed within the configured window (default 180 days), have a star count inside its band, and are not owned by the developer. Bands SHALL be ascending and non-overlapping; an invalid band configuration SHALL stop the application at startup. The same profile and configuration SHALL produce the same requests in the same order. Generation SHALL NOT call GitHub.

#### Scenario: Queries from skills and interests
- **WHEN** the developer's top skills are Python and Django (with dependency evidence) and their top interest is developer tooling
- **THEN** the queries include a Python language search, a Django skill search and a developer-tooling interest search, each run in every star band and restricted to public, non-archived, non-fork, recently pushed repositories inside the band that the developer does not own

#### Scenario: Every query in every band
- **WHEN** the bands are 20–999 and 1000+ and the plan holds a Python language search
- **THEN** it is requested twice, once restricted to 20–999 stars and once to 1000 or more

#### Scenario: README-only skill ignored
- **WHEN** the developer's only evidence for Rust is a README mention
- **THEN** no query is generated for Rust

#### Scenario: Budget respected
- **WHEN** the profile could produce 25 queries, there are two bands and the budget is 20
- **THEN** exactly 10 queries are planned, each in both bands (20 requests), allocated by the configured strategy shares

#### Scenario: Sparse profile
- **WHEN** the developer has no skills or interests that qualify for a query
- **THEN** no search is made, the discovery job completes, and the pool contains only previously interacted repositories, if any

#### Scenario: Only the minimum stars changed
- **WHEN** the minimum number of stars is set to 50 and the bands are not configured
- **THEN** the application starts, and the bands are 50–999 and 1000 or more

#### Scenario: Budget not a multiple of the bands
- **WHEN** the budget is 25 and there are 3 bands
- **THEN** the application starts with a configuration warning that 1 request of the budget is unused

#### Scenario: Skill query cut by the budget
- **WHEN** the skill strategy has room for 3 queries, the developer's sixth qualifying skill searches the topic `fastapi`, and `fastapi` is a topic of 3 of their own repositories
- **THEN** the skill query for `fastapi` is not planned, and the topic search for `fastapi` is planned if the topic strategy has room

#### Scenario: Leftover slots by largest remainder
- **WHEN** 5 queries are split by the shares language 1, skill 1, interest 1, topic 9, and every strategy has enough queries
- **THEN** topic gets 4 queries and one of language, skill and interest gets 1 (language, by strategy order)

#### Scenario: Default split unchanged
- **WHEN** the budget is 20, there are two bands and the shares are the defaults (language 2, skill 4, interest 3, topic 1)
- **THEN** language gets 2 queries, skill 4, interest 3 and topic 1, as before

#### Scenario: Open source is not searched
- **WHEN** the developer's strongest interest is "Open source", followed by AI / machine learning, and two of their repositories have the topic `open-source`
- **THEN** the first interest search is for AI / machine learning, and no query searches the topic `open-source`

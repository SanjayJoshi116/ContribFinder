## ADDED Requirements

### Requirement: Star ceilings vary between queries
The planned queries SHALL take turns in plan order between two star ceilings: the first, third and every further odd query SHALL use the full star band, and every even one SHALL use the same lower bound with a lower ceiling. The lower ceiling SHALL lie at two thirds of the band on a logarithmic scale, and at ten times the lower bound for a band without an upper bound. When the lower ceiling would not be above the lower bound, the full band SHALL be used. A query SHALL use the same kind of ceiling in every band, the number of requests SHALL NOT change, and keyword searches SHALL keep the full bands.

The recorded query text SHALL NOT include the ceiling, as it does not include the band. The run SHALL record for each request whether its ceiling was lowered, and the discovery yield report SHALL also show its figures per kind of ceiling, counting requests of runs from before this requirement as full bands.

#### Scenario: Two language queries
- **WHEN** the bands are 20–999 and 1000–9999 and the plan starts with a Python and a TypeScript language search
- **THEN** Python is requested with 20–999 and 1000–9999 stars, and TypeScript with 20–271 and 1000–4641 stars

#### Scenario: Open band
- **WHEN** a query with a lowered ceiling runs in the band of 1000 or more stars
- **THEN** it is requested with 1000–10000 stars

#### Scenario: Same plan again
- **WHEN** the same profile and configuration are planned twice
- **THEN** both plans have the same queries with the same ceilings

#### Scenario: Query changes its ceiling
- **WHEN** a query used the full band in the last run and moves to an even place in this one
- **THEN** its discovery records keep the same query text, and records it did not find again are removed as usual

#### Scenario: Report
- **WHEN** the yield report covers finished runs with both kinds of ceiling
- **THEN** it shows results and recorded candidates for full and for lowered ceilings

## ADDED Requirements

### Requirement: GitHub usage recorded per job
Each sync, discovery and keyword search job SHALL record how many GitHub requests it sent, how many were conditional and how many were answered as unchanged, how many were repeated, how many were refused by a rate limit, and the lowest remaining quota GitHub reported per kind of limit. Numbers of several attempts SHALL add up, and a failed job SHALL record them too. Recording SHALL send no additional request and SHALL NOT change the outcome of a job. The record SHALL contain no token, user name, repository name or request path, and SHALL NOT be returned by the API.

#### Scenario: Completed sync
- **WHEN** a sync sends 120 requests, 80 of them conditional, and GitHub answers 60 with 304
- **THEN** its job records 120 requests, 80 conditional and 60 unchanged

#### Scenario: Two attempts
- **WHEN** a sync sends 30 requests, is retried after a rate limit, and sends 90 more
- **THEN** its job records 120 requests and 1 rate-limited request

#### Scenario: Parallel analysis
- **WHEN** a discovery job analyzes repositories in 4 threads
- **THEN** the requests of all threads are in the job's numbers

### Requirement: GitHub usage report
An operator command SHALL report, for all time or the last N days, the recorded GitHub usage per job type: number of jobs, typical and highest request counts, the share of conditional requests answered as unchanged for the user's own and the shared response cache, repeated and rate-limited requests, and the lowest remaining quota. It SHALL print aggregates only, SHALL count jobs without recorded usage separately, and SHALL change no data.

#### Scenario: Report over finished jobs
- **WHEN** the operator runs the report after 3 syncs with 100, 200 and 300 requests
- **THEN** it shows 3 syncs with a median of 200 and a maximum of 300 requests

#### Scenario: Nothing recorded
- **WHEN** no job has recorded usage
- **THEN** the report says so and ends successfully

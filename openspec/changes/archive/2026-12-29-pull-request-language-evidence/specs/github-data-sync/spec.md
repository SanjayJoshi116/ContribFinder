## ADDED Requirements

### Requirement: Changed files of merged pull requests
After storing the contributor links, a sync SHALL read which files the user's merged pull requests to the linked repositories changed, for the pull requests the search returned. Pull requests to forks SHALL NOT be read, since they never count for the profile. It SHALL store only the kinds of file per pull request: the extension, or the known name of a file without one (such as `Dockerfile`). File names, paths and contents SHALL NOT be stored, also not in the response cache.

A pull request whose files were read SHALL NOT be asked for again, also when GitHub's list of its files was incomplete; that SHALL be recorded as not completely known. One sync SHALL read at most a configured number of pull requests (default 50), the newest first within a repository, and a retried sync SHALL continue that count. Pull requests left over SHALL be read by later syncs.

A pull request that cannot be read (not found, forbidden or another non-retryable client error) SHALL stay unread without failing the sync. When GitHub refuses one (403 that is not a rate limit, or 451), the sync SHALL NOT ask for the other pull requests of that project. When GitHub ends the step early, the contributor links and the files already read SHALL be kept. When a complete search no longer returns a pull request, its kinds of file SHALL be removed. They SHALL be deleted together with the contributor link.

#### Scenario: Files read once
- **WHEN** a sync has read the files of the user's 9 merged pull requests, and the next sync finds the same 9 and one new one
- **THEN** the next sync asks GitHub only for the files of the new one

#### Scenario: Only kinds of file are stored
- **WHEN** a merged pull request changed `src/secret_plan.py` and `Dockerfile`
- **THEN** the stored data for it is `py` and `dockerfile`, and holds no file name or path

#### Scenario: More pull requests than the limit
- **WHEN** the user has 120 merged pull requests, none of them read, and the limit is 50
- **THEN** the sync reads 50 and completes, and the next one reads 50 of the remaining 70

#### Scenario: Very large pull request
- **WHEN** GitHub's list of the files of a pull request is longer than the system reads
- **THEN** the pull request is recorded as not completely known and is not asked for again

#### Scenario: Unreadable pull request
- **WHEN** GitHub answers 404 for the files of one pull request
- **THEN** the files of the others are stored, the sync completes, and the next sync asks for that one again

#### Scenario: GitHub limits the requests while files are read
- **WHEN** the contributor links are stored, 10 of 30 pull requests are read, and GitHub then requires a wait above the configured maximum
- **THEN** the links and the 10 are kept, the contributions step is recorded as unfinished, and the profile is built


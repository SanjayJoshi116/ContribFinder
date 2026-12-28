## MODIFIED Requirements

### Requirement: External contribution ingestion
A sync SHALL collect the user's public contributions to repositories they do not own:
- merged pull requests authored by the user, up to a configured number;
- public push activity in the public events GitHub provides (the past 30 days).

For the contributed repositories with the most contributions, up to a configured number (default 20), the system SHALL store repository metadata, languages and topics as for owned repositories. It SHALL link them to the user as contributor with the number of merged pull requests and pushes observed, and the time of the latest one. A stored contributor link SHALL outlive GitHub's listing: a link with pushes SHALL be kept when the pushes are no longer listed, and a link with only pull requests SHALL be kept when the search or the list of repositories was cut off by a limit or GitHub marked the search answer as incomplete because it timed out. A link with only pull requests that a complete search no longer finds SHALL be removed. A stored push count SHALL NOT decrease, and counts from different syncs SHALL NOT be added up. Each sync SHALL check whether kept repositories whose stored metadata is older than the configured age (`REPO_STALE_AFTER`, default 12 hours) still exist publicly, up to a configured number and longest unchecked first, and SHALL remove the link of a repository that is gone, private or now owned by the user. A link to a repository that is still observed but cannot be read this time (forbidden, unreadable) SHALL be kept with its previous counts. Contributions observed under two names of one repository (renamed or transferred) SHALL be counted together. Private activity SHALL NOT be requested. If GitHub rejects the contribution search for the user as invalid, the step SHALL be recorded as skipped and the sync SHALL complete. A contributed repository that was renamed or transferred on GitHub SHALL be followed to its current name and stored under it; a repository that cannot be read (not found, forbidden or another non-retryable client error) SHALL be skipped without failing the sync.

#### Scenario: Merged pull requests recorded
- **WHEN** the user has 3 merged pull requests to `pallets/flask` and 1 to `psf/requests`
- **THEN** both repositories are stored with languages and topics, and linked to the user as contributor with 3 and 1 merged pull requests

#### Scenario: Own repositories excluded
- **WHEN** the user has merged pull requests to a repository they own
- **THEN** that repository is not linked as a contributed repository

#### Scenario: Contribution search rejected
- **WHEN** GitHub answers the contribution search with 422
- **THEN** the contributions step is skipped and the sync completes

#### Scenario: Contribution repository cap
- **WHEN** the user contributed to 35 repositories and the cap is 20
- **THEN** only the 20 repositories with the most contributions are stored and linked, and the job metadata records that the cap was applied

#### Scenario: Renamed contributed repository
- **WHEN** the user's merged pull requests point to `old-org/tool`, and GitHub answers requests for it with a 301 redirect to the repository's current API location, `new-org/tool`
- **THEN** the repository is stored as `new-org/tool` with its languages and topics and linked to the user as contributor

#### Scenario: Contributed repository temporarily unreadable
- **WHEN** a repository the user is linked to as contributor is still among their contributions but answers 403 during a sync
- **THEN** the repository is skipped, the sync completes, and the contributor link keeps its previous counts

#### Scenario: Contributions under an old and a new name
- **WHEN** the user has 3 merged pull requests to `old-org/proj` and 2 pushes to `new-org/proj`, which GitHub resolves to the same repository
- **THEN** one contributor link is stored with 3 merged pull requests and 2 pushes

#### Scenario: Push no longer listed
- **WHEN** a sync stored 2 pushes to `org/tool`, and a sync 40 days later finds no event for it
- **THEN** the link to `org/tool` still has 2 pushes and the time of the latest one

#### Scenario: Overlapping pushes
- **WHEN** one sync sees 3 pushes to `org/tool` and the next sees the same 3 and 1 new one
- **THEN** the link has 4 pushes

#### Scenario: Pull requests gone after a complete search
- **WHEN** a link has only pull requests and a complete search no longer returns any for that repository
- **THEN** the link is removed

#### Scenario: Kept repository deleted
- **WHEN** a kept repository answers 404 when it is checked
- **THEN** its contributor link is removed and it no longer provides evidence

#### Scenario: Kept repository read recently
- **WHEN** a kept repository was read an hour ago
- **THEN** the sync makes no request for it and keeps the link

#### Scenario: Search timed out
- **WHEN** links to 40 repositories have only pull requests, and GitHub answers the search with 3 of them, marked as incomplete
- **THEN** all 40 links stay with at least their previous counts, and the sync completes without another search request

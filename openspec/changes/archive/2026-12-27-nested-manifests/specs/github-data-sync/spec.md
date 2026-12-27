## MODIFIED Requirements

### Requirement: Dependency manifest ingestion
A sync SHALL read dependency manifests, at the root and in folders below it, for the user's most recently pushed owned non-fork repositories, up to a configured number of repositories (default 30). The supported manifests are requirements.txt, pyproject.toml, package.json, go.mod, Cargo.toml, pom.xml, build.gradle and build.gradle.kts. For each repository it SHALL read at most a configured number of manifests (default 8), those closest to the root first. Manifests inside configured excluded folders (vendored, generated, example, test, template and documentation folders, and folders whose name starts with a dot) SHALL NOT be read. When GitHub cannot list the whole repository, the sync SHALL read the root manifests only. For each repository the system SHALL store the dependency names found per ecosystem and manifest, replacing the previous set whenever it reads the repository. A repository that was not pushed to since a sync last read it completely SHALL NOT be read again until its dependencies are older than the configured age of dependency data (`REPO_STALE_AFTER`, default 7 days); it SHALL count as read. Dependencies read by anything that reads the root only SHALL NOT count as a complete read. Raw manifest contents SHALL NOT be stored. Manifests larger than a configured size SHALL be skipped. An empty repository, a repository without supported manifests, or a manifest that cannot be fetched (not found or forbidden) SHALL be skipped without failing the sync. A manifest that cannot be parsed, including one nested too deeply to parse, SHALL contribute no dependencies and SHALL NOT fail the sync or any other job that reads it. Rate limits and transient failures SHALL be handled as for other sync requests, and a retried sync SHALL NOT re-read repositories it already finished.

#### Scenario: Manifests stored
- **WHEN** an owned repository has package.json with dependencies `react` and `vite` at its root
- **THEN** the repository's stored dependencies are `react` and `vite` for the npm ecosystem from package.json

#### Scenario: Repository without manifests
- **WHEN** an owned repository has no supported manifest outside excluded folders
- **THEN** it has no stored dependencies and the sync completes

#### Scenario: Repository cap
- **WHEN** the user owns 50 non-fork repositories and the cap is 30
- **THEN** manifests are read only for the 30 most recently pushed, and the job metadata records that the cap was applied

#### Scenario: Forks skipped
- **WHEN** an owned repository is a fork
- **THEN** its manifests are not read

#### Scenario: Deeply nested manifest
- **WHEN** an owned repository's package.json nests arrays 100000 levels deep and its requirements.txt lists `django`
- **THEN** the repository's stored dependencies are `django` from requirements.txt only, and the sync completes

#### Scenario: Monorepo
- **WHEN** an owned repository has `apps/backend/pyproject.toml` listing `django` and `apps/frontend/package.json` listing `react`, and nothing at its root
- **THEN** its stored dependencies are `django` from `apps/backend/pyproject.toml` and `react` from `apps/frontend/package.json`

#### Scenario: Excluded folders
- **WHEN** a repository has manifests in `examples/celery/`, `node_modules/left-pad/` and `tests/project/`
- **THEN** none of them is read

#### Scenario: Many manifests
- **WHEN** a repository has 1 manifest at its root and 20 in folders below, and the limit is 8
- **THEN** the root manifest and the 7 closest to the root are read

#### Scenario: Repository too large to list
- **WHEN** GitHub reports that the file list of a repository is truncated
- **THEN** the manifests at its root are read and the sync completes

#### Scenario: Nothing pushed since the last sync
- **WHEN** a sync read a repository yesterday, and the next sync finds no newer push
- **THEN** no request is made for its files and its stored dependencies stay

#### Scenario: Pushed since the last sync
- **WHEN** a repository was pushed to after a sync read it
- **THEN** the next sync reads its manifests again

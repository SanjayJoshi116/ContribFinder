## Why

A merged pull request counts as evidence for every language with a share of 10% or more in the project, whatever it changed: a documentation fix in a Rust project becomes Rust evidence with a weight of 0.90. Measured on 8 public accounts and 743 pull requests, 41% of the pairs of project and language were touched by none of the pull requests read. The limit set before the measurement was 10%.

## What Changes

- A sync reads which files each merged pull request changed and stores only the kinds of file (`py`, `rs`, `dockerfile`), never file names.
- A merged pull request is evidence for a language of the project only when it changed a file of that language. The threshold for repeated contributions counts only those pull requests.
- A pull request that was not read, or whose file list is incomplete, counts as today. Unknown is never taken as "did not touch it".
- Each pull request is read once. One sync reads at most a configured number (default 50), so a first sync does not become minutes longer; later syncs read the rest.
- The evidence text says what was found: "2 merged pull requests that changed Python files".
- The privacy page names the stored kinds of file.
- Pushes keep today's rule: GitHub's events do not list files.
- **Changes what users are recommended**, through skill confidence. No scoring configuration changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-data-sync`: reads and stores the kinds of file merged pull requests changed.
- `skill-detection`: a pull request is evidence only for languages it touched; wording of the measurement command's rule.
- `data-controls`: the privacy page lists the new data.

## Impact

- Backend: `services/github/sync.py`, `repositories/models.py` (`UserRepository`, one migration), `services/profiling/` (`inputs.py`, `analysis.py`, `collectors.py`, `pull_request_languages.py`, a new module for the file map), settings, `core/checks.py`, `.env.example`.
- Frontend: `routes/PrivacyPage.tsx`. No API change.
- GitHub: one request per pull request in most cases (up to 3 for more than 100 files), at most 50 pull requests a sync.
- Depends on `contributed-topic-evidence`, which must be implemented and archived first. Without it a project's `python` topic would bring the removed evidence back.

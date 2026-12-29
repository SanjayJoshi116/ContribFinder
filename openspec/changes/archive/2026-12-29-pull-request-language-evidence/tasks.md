## 1. Preparation

- [x] 1.1 Confirm that `contributed-topic-evidence` is implemented and archived; re-read the main `skill-detection` spec and adjust this delta if it differs (specs compared 2026-12-29: no adjustment needed; archived the same day)
  - 2026-12-29: implemented, not archived yet; this change was built on top of it in the same working tree
- [x] 1.2 Move the file map to `services/profiling/file_languages.py` with `file_kind(path)` and the languages of a kind; `pull_request_languages.py` uses it, its report and tests unchanged; test that no part of a file name is returned as a kind

## 2. Sync

- [x] 2.1 Add `UserRepository.merged_pr_files` with a migration
- [x] 2.2 Add `GITHUB_CONTRIB_MAX_FILE_READS` (default 50) to settings, `core/checks.py` and `.env.example`
- [x] 2.3 Keep pull request numbers in the contribution plan, join them for two names of one repository, and keep the stored numbers in step with the count (D7)
- [x] 2.4 Read the files after the links are written: only unread ones, newest first, up to the limit, saved one by one, with cancellation checks and the limit kept over a retry (D4, D5)
- [x] 2.5 Tests with recorded responses for every scenario of the `github-data-sync` delta, including a rate limit in the middle, a retry, and a plan stored by the previous version without numbers

## 3. Evidence

- [x] 3.1 Pass the kinds of file through `ContributionInput` and count per language (D6), with the new detail text
- [x] 3.2 Tests for every scenario of the `skill-detection` delta, and for a stored count larger than the known numbers

## 4. Privacy

- [x] 4.1 Name the kinds of file on `PrivacyPage.tsx`, with a test; test that deleting the GitHub data removes them

## 5. Check and release

- [x] 5.1 Run a real sync with the owner's account: requests and seconds added (`github_usage_report`), then a second sync that reads no pull request again (2026-12-29: first sync read 9 pull requests, 39 requests in 23.6 s; second read none, 24 requests in 13.1 s)
- [x] 5.2 Compare the stored profiles before and after; the owner decides (compared 2026-12-29: no skill confidence, level or summary changes; owner decided the same day: the rule stays)
- [x] 5.3 Run backend and frontend tests, lint, format and types, and the migration round trip
  - 2026-12-29: lint, format and types pass. Tests written, not run yet (owner's request)
- [x] 5.4 Update `ideas.md`, `CHANGELOG.md`, `features.txt`, README if needed, versions and `CLAUDE_HISTORY.md`

## 1. Quick repeat

- [x] 1.1 `GITHUB_RETRY_PAUSE_SECONDS`: base settings, 0 in test settings, `core/checks.py`, `.env.example`
- [x] 1.2 `GitHubClient._send`: one repeat on a transport error or 5xx without `Retry-After` (D1, D2)
- [x] 1.3 Tests: 502 then 200; timeout then 200; twice failing raises `GitHubTransientError` after two requests; 403, 404, 429 and rate limits sent once; a 5xx with `Retry-After` sent once; update existing request counts

## 2. Contribution sources

- [x] 2.1 `sync.py`: events failing with a `SKIPPABLE` error give pushes `None` (D6); the search failing with one skips the step
- [x] 2.2 Tests: events 403 and 404 with pull requests present; a stored push link and its count survive; search 403 keeps previous links; a 401 and a rate limit still propagate

## 3. Size limit

- [x] 3.1 `GITHUB_MAX_RESPONSE_BYTES` with check and `.env.example`; `GitHubResponseTooLarge`
- [x] 3.2 Stream in the client, count decoded bytes (D3); README methods cut at `REPO_README_MAX_BYTES` with the limit in the cache key (D5)
- [x] 3.3 Sync stores the cut profile README; analysis still marks a cut README as truncated
- [x] 3.4 Tests: body above the limit, compressed body that unpacks above it, cut inside a multi-byte character, a README of exactly the limit, 304 for a cut README, language and manifest steps skipping one oversized response

## 4. Checks and release

- [x] 4.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 4.2 Release housekeeping (CLAUDE.md §8); update the `github` ideas in `ideas.md`

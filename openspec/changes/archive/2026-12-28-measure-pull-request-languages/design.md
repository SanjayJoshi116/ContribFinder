## Context

`contribution_skills` gives evidence to each catalog language that is the project's primary one or has a share of at
least `LANGUAGE_MIN_SHARE`, and to its topics. Evidence is one record per project, skill and source, so what a
correction would remove is a pair of project and language, not a pull request. In the one real profile stored,
9 pull requests in 2 projects give 16 of 111 records: too little to decide on.

`GET /repos/{owner}/{repo}/pulls/{number}/files` returns the changed files, 100 a page and at most 3000. The search
the sync already uses returns the number of each pull request; the client drops it.

## Goals / Non-Goals

**Goals:** a number that decides whether the correction is worth its cost.

**Non-Goals:** a table for pull requests, a new evidence rule, pushes, topics and frameworks (file names say nothing
about them).

## Decisions

**D1. Logins as arguments, token from `GITHUB_TOKEN`.** As `check_github_api` does. One user is signed in, so stored
users cannot answer the question. The operator picks accounts whose owners agreed or that belong to public
maintainers; the logins are neither printed nor logged.

**D2. The real rule, not a copy.** The command builds a `RepoInput` from the client's answers and calls
`repo_language_skills` with `LANGUAGE_MIN_SHARE`. If the rule changes, the measurement follows.

**D3. A small map from extensions and names to catalog skills.** Only for languages of the catalog, in the module of
the measurement, written by hand. A test checks that every value is a catalog skill and that every skill with a
GitHub language name has an entry. Extensions without an entry are reported, so a gap in the map shows as such and
not as a wrong pull request.

- Alternative: GitHub's own language list as a dependency. Hundreds of languages for a one-time question.

**D4. Limits.** 100 pull requests per login by default (`--limit`), at most 3 pages of files each; beyond that a pull
request is left out. A project is read once per run. The run stops at a rate limit: figures from half the accounts
would look complete. A run for five accounts is roughly 600 requests of the 5,000 an hour.

**D5. The decision, fixed before measuring.** At least 5 accounts, 50 pull requests and 30 pairs of project and
language. If 10% or more of the pairs are not touched, the correction gets its own change (table, sync, privacy page,
comparison of real profiles). If it is less, the idea is dropped with the numbers in `ideas.md`, and the command, the
client method, the map and this delta are removed before the change is archived. With
fewer pairs than the minimum, measure more accounts first.

## Risks / Trade-offs

- [Only the newest pull requests are read, so an older one may have touched the language] → A pair whose project has
  more merged pull requests than were read for it can look worse than it is. The report says when a limit cut off an
  account; repeat with a higher `--limit`.
- [Five accounts are not a sample] → They answer "rare or common", which is the question.
- [Answers with file names stay in the response cache] → For at most `GITHUB_ETAG_TTL` (a day), under a scope of its
  own that no user's data uses.

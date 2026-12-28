## Context

`API_VERSION` in `services/github/errors.py` is used by the client and by `oauth.py`. Both versions
were compared on 2026-12-26 for the public answers we read (user, repository list, repository,
languages, contents, issues, pull requests, community profile, latest release, labels, issue search,
events). Removed in the new one: `assignee` (issues, pull requests, search), `merge_commit_sha` and
`has_downloads`. We read `assignee or assignees` and neither of the others.

The first comparison showed no difference at all: GitHub's shared cache for requests without a token
answers with whichever version was asked for first. Requests with a token are not affected.

## Goals / Non-Goals

**Goals:** a supported version, and a warning before users notice a change.

**Non-Goals:** supporting two versions, checking endpoints that need a user's token.

## Decisions

**D1. Change the constant; keep reading `assignee`.** Harmless, and it reads bodies cached before the
change. The version joins the ETag cache key, so an old body is never confirmed by a 304 for the new
version. This costs one round of full answers after the release.

**D2. A management command, `check_github_api`,** instead of a test: the test suite never calls GitHub
(CLAUDE.md §5). It uses `GitHubClient` itself, so it checks the parsing code that production runs. It
touches no table; only the client's response cache may keep an answer.

**D3. It checks known values, not only the absence of errors.** Many fields are read with a default,
so a missing one would pass quietly. For fixed, long-lived public repositories (`pallets/flask`,
`octocat/Hello-World`, and `dependabot[bot]` for merged pull requests and events) it checks that languages, topics, licence, dates, labels, contents, community
files, issues, pull requests, a release and search results are not empty. It checks the shape of public
events, never that a certain event exists.

**D4. Version check through `GET /versions`,** which answered `["2026-03-10", "2022-11-28"]` on
2026-12-26. Our version missing is a failure; a newer one is a notice.

**D5. Own workflow, weekly and on demand,** with the read-only `GITHUB_TOKEN` (1,000 requests an hour;
the command sends about 15), pinned actions and no stored token. Not in the ruleset's required checks.
Exit codes as in `audit.mjs`: 0 fine, 1 a difference, 2 could not run, so an outage does not look like a
change.

## Risks / Trade-offs

- [A checked repository changes, for example drops its topics] → The message names the repository
  and the field; replacing it is one line.
- [Endpoints with a user's token (`/user`, token revocation) are not covered] → One real sign-in,
  sync and disconnect before the release.
- [GitHub pauses scheduled workflows after 60 days without activity in a public repository] → Same
  as for the dependency audit; `workflow_dispatch` remains.

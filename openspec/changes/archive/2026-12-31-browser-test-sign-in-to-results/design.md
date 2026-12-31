## Context

`GITHUB_OAUTH_BASE_URL` and `GITHUB_API_BASE_URL` are settings. `config/settings/e2e.py` sets both to `http://127.0.0.1:9`, where nothing listens; a browser even refuses that port. Tasks run inside the request that queues them, so the callback of the sign-in runs sync, analysis, discovery and generation before it answers.

The client asks for about 20 kinds of address. Most may be missing: 404 for a README, a manifest or a release is a normal answer.

## Goals / Non-Goals

**Goals:** the real code of every step, joined together, once. A stand-in small enough to read in one go.

**Non-Goals:** the progress display and the queue (tasks run inline here; the CI job `production-image` checks that worker and scheduler work together); errors and limits of GitHub (backend tests); whether the real GitHub still answers like this (`check_github_api`); a general imitation of GitHub.

## Decisions

**D1. A Node script beside `e2e-backend.mjs`, only with Node's own parts.** It is linted and tested like the other scripts. *Alternatives:* recorded answers inside Django: then the HTTP client would not be tested; intercepting in Playwright: it sees the browser's requests, not those of the server.

**D2. It checks what GitHub checks at sign-in:** client id, client secret, return address, single-use code, and that the verifier fits the challenge (PKCE). A stand-in that says yes to everything would hide a broken sign-in.

**D3. Every sign-in is a new developer** (`newcomer-1`, `newcomer-2`, …). So a second attempt and `--repeat-each` start without data, and no seeded copies are needed.

**D4. Fixed answers:** one developer with a Python repository whose `pyproject.toml` names Django, and three projects found by every search, one of them with an open "good first issue". Dates are counted back from today, so nothing gets too old. An address that is known but has nothing answers 404 or an empty list, as GitHub does.

**D5. An unknown address answers 501 and is remembered.** `GET /_requests` lists what was unknown and the revocations. The sign-in test fails when something unknown was asked, so a new request of the client is noticed instead of counting as "not there".

**D6. All tests run with the stand-in.** Two settings modules and two servers for one difference would cost more. The seeded users' tokens get 401 from it, so a test that calls GitHub by accident still fails its job. The time limit for GitHub rises from 0.2 to 2 seconds: it was short only because nothing answered.

**D7. What the test looks at:** the page after the sign-in, a skill of the profile, one of the stand-in's projects in the list with its reasons, and its issue. No rank and no count: the ranking must be free to change.

## Risks / Trade-offs

- [The callback takes seconds because every job runs in it] → Expected here; the test gets a longer limit for this one step.
- [Stored projects of the seed join the newcomer's candidates] → The test looks for the stand-in's project by name and allows others.
- [The stand-in and GitHub drift apart] → `check_github_api` watches the real answers. The stand-in only has to satisfy the client.

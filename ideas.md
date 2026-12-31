# Ideas

Gap analysis from 2026-10-20 (v0.12.4), with later rounds added 2026-10-21 to 2026-10-27
(v0.12.7–v0.12.35), 2026-11-03 (v0.12.54, v0.12.57)
and 2026-12-25 to 2026-12-31 (v0.12.81–v0.12.89, §19 and the module ideas). Nothing here is planned yet: each idea needs an
OpenSpec change before work starts. Ranking-visible items (marked †) must win on the selection benchmark and not regress on
a fresh holdout. Since 2026-10-28 they no longer wait for K-1 (judging real developers is
optional; `Bug_Backlog.md`).

Layout: the priority table, the module list, then the open ideas by when they can ship, then what has shipped.
"Can ship now" (no ranking change) runs in the priority table's order: discovery and
repository data, freshness and client, platform and tooling, then evaluation. "Ranking-visible"
holds the ranking-visible ideas (including what is left of §11 and §12, whose measurement and
cleanup shipped) and the follow-ups of §4, whose ideas have shipped. Shipped ideas are listed
only in "Shipped"; §7, §8, §10, §13, §17 and §19 shipped whole, so they have no section above. Section numbers
(§1–§19) are stable, because other documents cite them, so they are not in numeric order
(reordered 2026-10-26, after v0.12.26).

## Priorities

Open ideas only, in suggested order within each cell. † = changes what users are recommended
(must win on the benchmark).

| | Cheap | Expensive |
|---|---|---|
| **High value** | significance gate for ranking changes (§3); opportunity qualifiers† (§6) | content-based `not_code`† (§11, needs a judged sample); responsiveness signals† (§2); user intent / preferences† (§1, goals shipped); upstream dependencies† (§6); `similar_repo` from saves† (§6) |
| **Lower value** | IDF weighting† (§1); per-owner diversity cap† (§1) | discovery-recall metric (§3); second judge / κ (§3); server page clamping (§14, API change); stored activity (§16, migration); periodic resync (§9, budget); GitHub budget load model (§5, `github_usage_report` has the numbers); starred repos† (§6, privacy disclosure) |

Not ranked yet: the open ideas of `repositories`, `issues`, `feedback`, `core`, `config`, `evaluation`, `e2e`, `discovery`, `keyword_search`, `matching`, `ranking`, `features/recommendations`, `features/issues`, `features/feedback`, `features/search`, `features/sample`, the frame `app` to `lib`, `scripts/`, `tools/api-types` and `.github/` (below), acting on the discovery
yield report† (§12, needs runs), intervals on the feedback-report shares (§4, needs traffic), dismiss reasons against grades (§4, needs real-developer grades),
label bands† (§4), time decay on skill evidence† (§1), pooling bias (§3), accessibility and
observability (§5), interface revamp (§18, owner request; design direction first).

## Modules

Every module of the project, as of 2026-12-31 (v0.12.89).
The numbered sections (§) are grouped by topic. Ideas found by exploring one module are listed
after the tables, as P1 to P3: P1 = a gap in what the app does or promises today, P2 = clear value
for users or operation, P3 = a larger bet or a small extra. The details of every module
with shipped ideas are at the end of "Shipped".

- ✅ completed: explored, and its P1 and P2 ideas shipped.
- 🟡 explored, something left (listed below): `repositories` and `issues` are built, but wait for the
  owner's judging (K-8, K-9); `feedback` and `core` have one idea left each;
  of `config`, `evaluation` and `e2e` the ideas with a change are built in v0.12.89, the others are open;
  `keyword_search`, `matching`, `ranking`, `features/recommendations`, `features/issues`, `features/feedback`, `features/search`, `features/sample`, the frame (`app` to `lib`), `scripts/`, `tools/api-types` and `.github/` are explored, nothing is built yet; `discovery` has new ideas from a second round.
- No mark: not explored as a module of its own.

A service or frontend module carries the mark of the module it was explored with.

**Backend apps** (`apps/backend/`)

| Module | What it holds |
|---|---|
| `accounts` ✅ | users, sign-in and session, audit events, data deletion endpoints |
| `github` ✅ | GitHub account and profile, sync task |
| `jobs` ✅ | tracked background jobs, sync status, data versions, job recovery |
| `developers` ✅ | developer profile, skills, interests and their evidence |
| `repositories` 🟡 | shared repository data, candidate pool, discovery |
| `issues` 🟡 | shared issues and their analysis, recommended issues |
| `recommendations` ✅ | scoring configurations, recommendations and reasons, keyword search |
| `feedback` 🟡 | feedback events, saved and dismissed repositories |
| `core` 🟡 | health, authentication class, error views, checks, throttling, security policy, admin bases |
| `config` 🟡 | settings, URLs, Celery, error format |
| `evaluation` 🟡 | benchmark, holdout and baseline data (no code) |
| `e2e` 🟡 | seed data for the browser tests |

**Backend services** (`apps/backend/services/`)

| Module | What it holds |
|---|---|
| `github` ✅ | OAuth, API client, sync, repository storage, typed errors |
| `profiling` ✅ | skills, interests, experience and summary from the evidence |
| `discovery` 🟡 | search queries, filters, pool order, search yield |
| `keyword_search` 🟡 | keyword rules and queries, search run |
| `repositories` 🟡 | repository analysis, lifecycle, staleness, refresh backlog, setup facts |
| `issues` 🟡 | label normalization, type and difficulty, technologies, title language, open pull requests and offers that name an issue |
| `matching` 🟡 | feature loading and match signals |
| `ranking` 🟡 | pipeline, score, explanations, generation, freshness, activation |
| `evaluation` 🟡 | benchmark runs, metrics, judging sheets (projects and issues), feedback report |
| single files | accounts, sessions, audit, encryption, data deletion, data versions, jobs, job guard, job progress, locks, dispatch, errors, feedback, text |

**Frontend** (`apps/frontend/src/`)

| Module | What it holds |
|---|---|
| `features/auth` ✅ | sign-in guard and errors, return path, and the parts of the account page (disconnect, devices, "Your data") |
| `features/sync` ✅ | sync progress, repository and contribution lists (with the choice of what counts), tab title |
| `features/profile` ✅ | skills, interests, languages, evidence, hidden entries, learning goals |
| `features/discovery` ✅ | discovery status card |
| `features/recommendations` 🟡 | list, filters, cards, detail page |
| `features/issues` 🟡 | list of all issues that fit, issue detail page |
| `features/feedback` 🟡 | save and dismiss actions, saved and hidden projects |
| `features/search` 🟡 | keyword search page |
| `features/sample` 🟡 | public sample page |
| `app`, `api`, `routes`, `components`, `lib` 🟡 | query client and session, API client and generated types, pages, shared components, formatting |

**Tooling**

| Module | What it holds |
|---|---|
| `scripts/` 🟡 | start, stop and setup runners, version check, dependency audit |
| `apps/frontend/tools/api-types` 🟡 | API type generator |
| `.github/` 🟡 | CI, dependency audit, weekly GitHub API check, Dependabot |

## Module `repositories`: open ideas

The module's ten ideas were built in v0.12.86 (details at the end of "Shipped"). Left:

- **Recommend another issue instead†.** Since v0.12.86 an issue that an open pull request already mentions
  has a note. Second step: recommend another issue instead while that pull request is alive (in the
  measured pool 27 of 100 recommended issues were named by one, and only 2 of those pull requests had
  been quiet for more than 180 days). A minimum: only the 100 last updated pull requests are read.
- **Judge the two discovery changes†** (`Bug_Backlog.md` K-8): lower star ceilings and stored projects as
  candidates are built, but the blind samples of their designs are not graded yet.

## Module `issues`: open ideas

The module's eight ideas were built in v0.12.87 (details at the end of "Shipped"). Left:

- **Judge the three changed issue rules†** (`Bug_Backlog.md` K-9): technologies, "beginner" and "not ready to
  start" are built, but the owner's blind sheet is not graded yet. The review of 2026-12-30 changed two of
  them (HTML and CSS are no main language, labels such as "S-blocked" count), so the sheet judges the
  corrected rules.

## Module `feedback`: open ideas

The module's other seven ideas were built in v0.12.88 (details at the end of "Shipped"). Left, with the OpenSpec
change `hide-issue`, not built: it waits for the judging of the issue rules (K-9) and for `issue-list`. It would
change the ranking if built the obvious way.

**P2: clear value**

- **Hide an issue.** Only whole projects can be hidden. An issue the user has read and does not want keeps its place in the
  project and on the page "Issues" until it closes, and places are scarce: 15 of the 27 projects with matching issues use all
  five. "Not this one" lets the next one move up, and would be the first feedback on issues beyond opening them (§3, K-3).
  Careful: the kept issues also give the project's issue signal, so leaving a hidden one out before the matching would change the
  project's score, against "feedback never changes the ranking". Compute the signal from all issues, and leave the hidden
  ones out only when choosing which to show. Needs a table; after the judging of the issue rules (K-9).

## Module `core`: open ideas

The module's other ideas were built in v0.12.88 (details at the end of "Shipped"). Left, with the OpenSpec change
`admin-through-github`, not built: it waits for the owner (2026-12-30: "not now"). The app is not hosted yet:
(hosted) means that it matters before the first deployment, not today.

**P1: gaps in what the app does or promises today**

- **No password at the admin (hosted).** `/admin/login/` is a plain Django page: passwords can be tried there without a limit, and
  failures are not in the audit trail. Everybody else signs in through GitHub, and the admin accepts that session as well when the
  account is marked as staff. So send the admin's login page to the GitHub sign-in, which is limited and
  audited, instead of building a second protection. Marking an account as staff then needs a small command, as
  no password account is left to do it. The admin must stay reachable: it is the only way to deactivate a user. Locally there is no staff
  account yet, so nobody loses access. Owner decision: the admin would then depend on GitHub and on that account's security.

## Module `config`: open ideas

Explored and reviewed 2026-12-31 (v0.12.88) from the code (`config/`, `core/checks.py`, `core/startup.py`), the spec `api-platform`,
the backlog (batch 26), `.env.example` and the Docker files, and by starting the settings with wrong or unchanged values. Of 19 ideas
12 are left; the others are under "left out" with the reason. None changes the ranking. (hosted) means that it
matters before the first deployment, not today; no host is chosen yet.

Ten of them have an OpenSpec change and were built in v0.12.89; `settings-match-promises` is archived, the others stay open until their tries are done:

| Change | Ideas |
|---|---|
| `name-the-wrong-setting` | say which setting is wrong; notice a misspelled setting |
| `settings-match-promises` | GitHub scopes; privacy page |
| `production-start-safeguards` (hosted) | database limit; example values; health probes; encrypted Redis; `volatile-lru` of the worked deployment |
| `production-image` (hosted) | production image in CI; the admin's styles and scripts |

Without a change: "Try the app without a GitHub app" (waits for the presentable profile of the module `e2e`, and its sign-in is an open question) and
"One worked deployment" (waits for a host).

**P1: gaps in what the app does or promises today**

- **Say which setting is wrong.** The spec promises that a wrong value is reported as a configuration error. That works for lists,
  JSON and ranges, but not for plain numbers: `GITHUB_MAX_PAGES=ten` or an empty `GITHUB_MAX_PAGES=` ends in a traceback with
  `invalid literal for int()`, and `LOG_LEVEL=info` (small letters) in "Unable to configure logger 'django'", without the setting's name.
  Switches are worse, because nothing is reported: any word that is not a known "yes" counts as "no", so
  `SECURE_SSL_REDIRECT=enabled` turns the redirect to HTTPS off. An empty `DATABASE_URL=` starts without a database, and an empty
  `FRONTEND_URL=` leaves the sign-in without a target. Read numbers and switches through helpers next to `env_json`, treat an empty value as the
  default everywhere (as `env_json` does), refuse an unknown switch value, and accept a log level in any case.
- **Do not ask GitHub for more than promised.** `GITHUB_OAUTH_SCOPES=repo` passes without a word: users would be asked for access to their
  private code, which the app refuses to read anyway, while the landing and privacy pages say that only public data is read and no extra
  permission is granted. A system check that allows only `read:user` and `user:email` is safer than a list of forbidden scopes.
- **Give up waiting for the database (hosted).** Redis and GitHub have time limits, PostgreSQL has none: a connection to an address that does
  not answer waited 28 seconds, with a limit of 3 seconds it took 5 (start included). So the health answer cannot say 503 in the case it exists for, and
  web processes hang. One line: a default `connect_timeout` of a few seconds in `DATABASES`. A value in `DATABASE_URL`
  (`?connect_timeout=5`, works today) must win. A database on the same machine refuses at once, so local use does not show it.
- **Refuse to go live with the example values (hosted).** Production starts with `DJANGO_SECRET_KEY=change-me`, without GitHub
  credentials, and with `FRONTEND_URL` on `localhost`, where every sign-in would then end. The first two give only a warning in
  the log, the third nothing. `FRONTEND_URL=example.com` (no `https://`) passes as well. Make these errors in production only.

**P2: clear value**

- **Start the production image in CI.** Tests cover the production settings one by one, but nobody starts the image: no CI job
  builds it. Build it, migrate, start the web server, worker and scheduler, and ask for the health address and a style file of
  the admin. Docker is not installed on the owner's machine, so CI is the only place that would notice a broken image. Same step: the image installs the
  test and lint tools. Its default should be `--frozen --no-dev`; Compose passes its own value already and keeps them.
- **Notice a misspelled setting.** `DISCOVERY_MAX_QUERYS=3` is ignored without a word, and the default applies. Compare the names in `.env`
  with those in `.env.example`, which a test already keeps complete, and warn with the closest name. Only the file: the
  environment is full of names of other programs. Same step, one line in `.env.example`: a comment needs its own line, and a value with `#` needs
  quotes, because Node (`npm start`) and Python (`npm run manage`) read both cases differently (tried; quoted values are read the same).
- **Keep the privacy page true.** It states 14 and 90 days in fixed text, while the four settings behind them can be changed. Only a
  comment in `.env.example` asks to change the page too. `test_privacy_coverage.py` can compare the defaults with the text, and a
  changed value should give a warning at startup.
- **Serve the admin's styles and scripts (hosted).** `STATIC_ROOT` is set, but nothing collects or serves the files, and no document
  says that somebody must. The admin would come without styles and scripts, and it is the only way to deactivate a user. WhiteNoise (a small
  dependency) with `collectstatic` in the image needs no second server; otherwise a documented step for the web server in front.
- **Let probes reach the health address (hosted).** The README says that probes can use plain HTTP, but many load balancers
  call the server by its IP address, and that gets 400 because of `ALLOWED_HOSTS` (tried). Answer the health address before the
  host is checked: it returns no address and no personal data. The other pages keep the check. Not needed where the probe can send a host name,
  so decide with the host.
- **Redis with encryption (hosted).** Many hosted Redis services need `rediss://`. The settings load, but Celery's result store refuses the
  address. No task result is ever read, so remove the result store. The task queue then still connects without checking the certificate.
  `?ssl_cert_reqs=required` at the end of the address solves both today (tried without a server: queue, cache and health check
  all ask for the certificate; the spelling `CERT_REQUIRED` breaks the cache). So: a system check that wants this ending, and a line in `.env.example`.

**P3: larger bets and small extras**

- **Try the app without a GitHub app.** Who wants to look or contribute must register an OAuth app first, then wait for a sync. The browser
  tests already have seeded users, sessions and a runner (`e2e` settings, `scripts/e2e-backend.mjs`). `npm run demo` could start the app on
  them, with its own database and GitHub switched off. Open question: how the browser gets the session, as the tests set the cookie
  themselves and there is no sign-in without GitHub. The stand-in for GitHub of `browser-test-sign-in-to-results` would answer it: the demo signs in there. It must stay impossible in production, as the `e2e` app is today. PostgreSQL is still needed. After
  the presentable profile of the module `e2e`; the public page `/sample` covers the first look.
- **One worked deployment (hosted).** The Compose file is for development, and no document shows who serves the web app, the API and the
  admin together. One tested example with a proxy, once a host is chosen. Belongs in it: a short first value for
  `SECURE_HSTS_SECONDS`, and the Redis setting `volatile-lru`. Queue and cache share one Redis, and with that setting a full Redis drops only
  entries that expire anyway (the cache), never waiting jobs.

Suggested order: as in the table. The two (hosted) changes do not depend on each other and can wait until a deployment is planned.

Considered and left out:

- **removed in the review of 2026-12-31:**
  - reading `.env` the same way everywhere, with a warning: no value in the owner's file is affected, and a line in `.env.example` is enough (above);
  - remembering which settings made a result: a second fingerprint next to the version of the rules. Now part of "Give rules a version"
    (module `ranking`); the owner's `.env` changes none of the settings concerned;
  - changing the secret key without signing everybody out: signing in again is one click, a planned change is rare, and after a leak
    the old key must not be accepted. The address hashes in the audit trail no longer match afterwards, and they expire after 90 days;
  - error codes as a list in the API schema: listed under `tools/api-types`, where the types are made;
  - a command that lists changed settings: `.env` holds them already, next to the defaults in `.env.example`;
  - describing each setting once, in one table: large, and the tests already catch what is forgotten;
  - a second Redis address for the queue: the right Redis setting is enough (above);
- a time limit for single database queries: no slow query is known, and migrations and jobs would need an exception;
- splitting `base.py` (618 lines) by topic: it reads well from top to bottom, and nothing gets easier for a user or operator;
- moving `config/exceptions.py` or the settings checks: left out for the module `core` already;
- settings that can be changed in the admin while the app runs: a second source of truth, and weights are versioned rows already;
- secrets from files (`..._FILE`): a wrapper around the start does it; reconsider with a real host;
- a stricter cookie name (`__Host-`): helps only when other sites share the domain. Reconsider if the app is hosted on one;
- already listed elsewhere: Sentry and metrics (§5), a "doctor" command and logs as JSON (module `core`), errors for pages the browser
  navigates to (§15).

## Module `evaluation`: open ideas

Explored and reviewed 2026-12-31 (v0.12.88) from the data (`evaluation/`), `services/evaluation/`, the commands, the spec
`recommendation-evaluation` and the backlog, and by measuring `benchmark-v1` and the local data in memory. The holdouts were only used to see how much they can
tell, not to choose anything. Of 21 ideas 15 are left; the other six are under "removed" with the reason. None changes the ranking.
The review found two mistakes and a gap (`Bug_Backlog.md`, batch 96).

Ten of them have an OpenSpec change and were built in v0.12.89; `longer-benchmark-pools`, `judge-in-terminal` and `blind-sheets-that-decide` are open, the others archived:

| Change | Ideas |
|---|---|
| `blind-sheets-that-decide` (before the sheet of K-9 is written) | say when a sheet cannot decide; use the third of the rows that decides nothing |
| `judge-in-terminal` | a judging task somebody finishes |
| `project-sheet` (unblocks K-8) | one blind comparison for everything, as far as it is needed today |
| `private-real-benchmark` | keep real developers out of the public repository |
| `longer-benchmark-pools` | longer pools; learning goals in the data (also "Benchmark projects like real ones" of the module `matching`) |
| `evaluation-report-context` | simple orders; what the benchmark cannot see |
| `holdout-record` (before the next scoring configuration) | use each holdout once, and prove it |

What was measured:

| NDCG@10 on | random order | most shared technologies | invented search rank | v1 | v2 (active) |
|---|---|---|---|---|---|
| `benchmark-v1` | 0.69 | 0.908 | **0.985** | 0.946 | 0.966 |
| `holdout-v1` | 0.70 | | 0.964 | 0.957 | 0.934 |
| `holdout-v2` | 0.72 | | 0.967 | 0.989 | 0.979 |
| `holdout-v3` | 0.76 | | 0.893 | 0.974 | 0.982 |

**P1: gaps in what the app does or promises today**

- **Give the developers pools longer than the list that is measured.** Four of the five metrics look at the first 5 or 10 places, but a
  pool holds only 6 to 12 projects (10 to 12 on the benchmark). So Recall@10 of a random order is 0.91 there and 1.0 on every holdout, and Precision@10
  can hardly move. Tried with the whole catalog of 40 projects for everybody, missing grades counted as 0: a random order falls to Recall@10 0.24 and NDCG@10 0.18, v2
  only to 0.939. So this is what separates knowledge from chance. It needs 175 more grades for the six developers.
- **An improvement rule that fits the size.** The rule allows other metrics to drop by 0.01, but with six developers one project more or
  less in the first five is already 0.033: the tolerance allows nothing. It is also too easy: 7 to 8% of random changes of the v2 weights count as an
  improvement (42 of 500, again 22 of 300). A tolerance of one place alone makes it easier still (51 of 300). Asking also that at least three developers win and none
  loses accepts none of the 300. Decided 2026-12-31 on the longer pools: the rule stays for now (`longer-benchmark-pools` D10); look at it again with real developers.
- **A judging task somebody finishes.** Everything waits for a real developer (K-1), and both sheets are unfinished: `real-a` has 3 of 39
  grades, `real-a-v2` none of 40. One row at a time in the terminal, for every kind of sheet, stop and go on at any time.
- **One blind comparison for everything.** Two groups go in, a mixed sheet and a key come out, the totals come back. The change covers the two that
  wait: stored projects against the pool, and lowered against full star ceilings. Other sources when something asks for them.
- **Say when a sheet cannot decide.** The acceptance rules are close to tossing a coin. Simulated with 20 graded rows per side:

| Rule | Really equal | New one worse | New one much worse |
|---|---|---|---|
| K-9: mean grade not lower | accepted in 52 to 55% | 24% (mean 0.8 instead of 1.0) | 6% (0.6 instead of 1.0) |
| K-8: relevant finds, minus 2 of 20 | 79% | 56% (40% relevant instead of 50%) | 31% (30% instead of 50%) |

  An interval and a third answer, "cannot tell". It will be the usual one: with 30 rows per side, a side that is 0.4 worse is recognized in half the cases. What
  happens then is for the owner to decide, for K-9 before the key is opened.

**P2: clear value**

- **Use the third of the rows that decides nothing.** An issue sheet gives 20 of its 60 rows to issues that both sides chose. On the local data 52 issues are
  only in the old choice and 45 only in the new one, so 30 per side can be judged instead of 20. Showing some rows twice was dropped from this idea: five
  repeated rows say little about how steady a judge is.
- **Show simple orders next to every result.** The table above would have been visible from the start: 0.966 sounds excellent, but the invented
  search rank does better. That rank was written by the author of the grades (on average 2.4 for grade 2, 8.8 for grade 0), so it says something
  about the data, not about GitHub. For a real developer the same row answers the most important question: are we better than GitHub's own order?
- **Say what the benchmark cannot see.** Without the signal `issue_fit` no metric of any of the six developers changes, and `framework` matters for one
  of them only. A change there can neither win nor lose. Leaving out one signal after the other shows this before somebody spends a week.
- **Use each holdout once, and prove it.** All three are used, a person has to remember that, and `activate_scoring_config` only asks people to look
  at the holdout themselves. Record each use in a committed file; the activation reads that record, not the holdout.
- **Keep real developers out of the public repository.** An export holds the skills, interests and 40 projects of one person. The name is left out, but the rest may
  point to them. `benchmark-v2.json` is not ignored by git today. Keep the file local and commit only its results.
- **Learning goals in the data.** Since v0.12.85 goals shape the ranking, but the dataset format has no field for them and the export
  leaves them out. So the strength 0.40 (`learning-goals`, open task) can only be judged by looking at one list.
- **Save a list, compare later.** `preview_config` compares configurations only, not rules in the code. Write the current list with its issues and signals to a file;
  compare any later state with it. Works for code, settings and configurations alike. No change yet: for K-9 writing the sheet already saves the old choice, and
  `preview_config` has not been tried on a real list. Do it with the next change of rules.
- **Ask real lists the same questions each time.** Most findings of the modules `matching` and `ranking` came without a single grade: which signal
  decides, how many projects with one known technology are "Strong", how many reach the highest issue value, how many labels are
  given. One read-only command (`list_report`) with totals over all users. No change yet: do it with the first of those ranking ideas, which decides what must be in it.

**P3: larger bets and small extras**

- **Judge what comes before the ranking.** The benchmark starts from finished skills and analyzed issues, so changes of evidence weights,
  catalog and issue rules cannot be measured (K-3). Personas described by repositories and issue texts would run through the
  whole way. Large, but the last three releases changed mostly these stages.
- **Show only what moved.** Comparing two configurations prints both top tens of every developer below each other. `preview_config` already
  has a list of what entered, left and moved, with the signal behind it: use it here too.

Removed in the review of 2026-12-31:

- rules that need no judge, as tests: the same idea is in the module `matching` (P2) and stays there. Tried on both stored configurations: a contribution
  file, newer activity, more confidence, one more fitting issue and the order of the input never lower a score. One more shared technology does
  in 163 of 533 cases, by up to 0.08, when it is known less well than the rest. The finding is already described there;
- one sheet per question: of the 45 issues only chosen now, 36 have no changed analysis of their own, so no single rule can be named for them, and the rest are too few to
  decide anything;
- history as the judge (where does the project of somebody's first merged pull request land?): languages, topics, activity and issues of that time cannot be read back, so
  it would measure today's data against an old choice, and it needs the accounts of people who did not ask for it;
- volunteers as judges: nothing to build once the terminal task and the private file exist. A sentence for contributors is part of `judge-in-terminal`;
- how much feedback is enough: a formula answers it. Telling a positive share of 60% from 50% takes about 390 decisions per configuration, 55% from 50% about 1,560.
  With one user that is out of reach;
- a diary of decisions: designs, the backlog and `CLAUDE_HISTORY.md` hold them. Only holdout uses need a file that a command can read;
- first the projects on which two configurations disagree (part of the judging task): the choice would favor the two compared at that moment.

Considered and left out:

- searching for the best weights by computer: with this data it finds noise (see the random changes above). Reconsider with real developers;
- dropping `openness`: without it NDCG@10 is slightly higher on three of the four datasets and equal on the fourth, but by at most 0.017, and the
  holdouts must not choose. Worth a look once pools are larger;
- a language model as judge: no AI provider is chosen (Phase 6), and it would grade the same texts that the ranking reads;
- more metrics: the five we have already move together. Better data first;
- grades from feedback: left out for the module `feedback` already;
- a page in the app for judging: users have Save and Hide, and the judge is one person at a terminal;
- a trend over releases: `baselines.json` has a history in git;
- a comparison of two search plans that also stores the finds (module `discovery`, "Try a plan without storing anything"); effects of a configuration
  on all users (module `ranking`); views as a signal (§4).

## Module `e2e`: open ideas

Explored and reviewed 2026-12-31 (v0.12.88) from the code (`apps/backend/e2e/`, `config/settings/e2e.py`, `apps/frontend/e2e/`,
`playwright.config.ts`, `scripts/e2e-backend.mjs`), the spec `web-client`, the backlog (batches 25, 30, 47), the logs of three CI
runs, and a temporary browser test on the seeded data. Of 13 ideas eight are left; the other five are under "removed" with the reason. None changes the ranking.
The review found four accessibility mistakes (`Bug_Backlog.md`, batch 97).

Six of them have an OpenSpec change and were built in v0.12.89; all are archived:

| Change | Ideas |
|---|---|
| `check-every-page-in-browser` (before the interface revamp, §18) | fail on any error in the page; one walk through every page; fixes the four mistakes |
| `browser-tests-for-leaving` | cover the actions that end a session or an account |
| `browser-test-sign-in-to-results` | test the way every user takes |
| `seed-hard-cases` (after the first) | seed the bad days; seed awkward projects |

What was found:

- The tests are quick: 14 tests in 13 seconds, 25 with seeding, build and start (CI run of 2026-12-30), all passed at the
  first try in the three runs. The CI job takes 2 to 4 minutes, mostly for installing. So more tests cost little.
- Of the 20 requests that change something, 12 are never sent by a browser test: start a sync, start a search, set goals, hide a skill, leave
  out a contribution, change a reason for hiding, unsave (two addresses, one unused by the app), sign out, sign out other devices, disconnect,
  delete the account.
- Tried in the review: every page at 1280 and 375 px, light and dark. No page error, no server error, nothing wider than the window, one main heading each. The accessibility check
  (axe) found four mistakes, three of them contrasts. Logging out, signing out other devices, disconnecting and deleting the account work, the last two also
  while GitHub cannot be reached.

**P1: gaps in what the app does or promises today**

- **Test the way every user takes: sign in, sync, first results.** The tests start with a finished session and finished jobs, so nobody
  checks in a browser that "Continue with GitHub" ends in a list of projects. A small stand-in for GitHub on a local port answers sign-in, profile, repositories,
  search and issues for one invented developer. The jobs run inside the request here, so the progress display is not covered by it.
- **Fail on any error in the page.** Only violations of the security policy make a test fail. An uncaught JavaScript error, a failed file or
  a server error (500) in the background goes unnoticed as long as the text a test looks for appears.
- **Cover the actions that end a session or an account.** Deleting the account, disconnecting GitHub, signing out and signing out other
  devices are promises of the privacy and account pages, and only tests of single parts check them.

**P2: clear value**

- **One walk through every page.** Opens every page, in a wide and a phone-sized window, light and dark, and checks
  the same things everywhere: no error, no sideways scrolling, one main heading, and the automatic accessibility check
  (axe, a new development dependency; also §5 and §18). A safety net for the interface revamp, so build it before that.
- **Seed the bad days too.** Every seeded job is completed, and every user has a full list. Reduced in the review to three states: the first sync failed, a refresh waits for
  GitHub's limit, nothing was found. The texts of the others (rejected token, no worker, everything hidden) are a matter for component tests.
- **Seed awkward projects.** All 25 are Python, equally active, with short English names and texts, so nothing ever wraps, is cut off or is missing. Give
  one user of their own a few with the longest possible name, no description, Chinese or right-to-left text, twenty topics, unknown activity, a released name.
- **Take the README pictures from seeded data.** They show the owner's real profile, were taken by a script that was not
  kept, and wait to be retaken again (`distinct-card-reasons`, `issue-list`). `npm run screenshots` on a presentable invented
  profile makes this one command and keeps private data out. The same profile serves `npm run demo` (module `config`). No change yet: the interface revamp (§18) changes every
  picture, so build it with its first step.

**P3: larger bets and small extras**

- **Run the real worker once.** The tests run jobs inside the request, so progress and the refresh of the page when a job ends are never
  tested with a real queue. Smaller since the CI job `production-image`: it proves that web server, scheduler and worker work together, and component tests cover the
  progress and the refresh. One CI job with Redis and a worker, and one test with the stand-in for GitHub. No change yet: decide after `browser-test-sign-in-to-results`.

Removed in the review of 2026-12-31:

- show what the browser tests do not touch: searching the code for the addresses that change something took a minute, and nobody would act on the list. What stays untested
  in a browser (goals, hidden skills, contributions, the reason for hiding, unsave) can be undone and has tests on both sides;
- compare pictures of the pages: during the interface revamp every picture changes on purpose, so each step would only store new ones. The walk through every page
  notices what breaks (width, contrast, headings, errors);
- a visitor who clicks at random: the same errors are now looked for on every page and in every test. A weekly run that fails at random needs somebody who reads it;
- two tabs: a component test shows that lists are fetched again when the window gets the focus and the versions changed, and the browser adds only the focus itself;
- name tests that needed a second try: Playwright already prints them as "flaky" at the end of the log.

Considered and left out:

- Firefox and Safari: the app uses little that differs between browsers. Reconsider when it is hosted; then the walk through every page is
  the one test worth repeating there;
- several tests at the same time: 13 seconds need no speeding up, and each user would need its own data;
- the tests against the real GitHub: needs an account and its password in CI, and breaks with every change of their page.
  `check_github_api` watches the real answers;
- the tests on the production image: CI starts that image and checks its health (`production-image`, module `config`);
- seeding through the app instead of the database: slower, and one broken page would fail every test;
- waiting after each test for late violations: accepted before (E2E-3).

## Module `discovery`: open ideas

Explored 2026-12-31 (v0.12.88) from the code (`services/discovery/`), the spec `repository-discovery`, the local database (read only: one
developer, five runs, 40 candidates), the search plan of eight invented developers and 11 answered questions to GitHub's search. A first round
(2026-12-29, with `repositories`) led to the lower star ceilings and the stored projects, which still wait for the owner's judging (K-8). Judge
those first: most ideas below change the same searches. Not reviewed yet, and none has an OpenSpec change. † means that users get other
recommendations, so the rules for ranking changes apply. The benchmark starts from fixed pools and cannot see a better search, so these need
a blind sample as in K-8, or the recall measure of §3.

What was found:

- **GitHub's order picks the list, ours only sorts it.** A run records about 570 finds and keeps 40 projects (local limit; the default is 300,
  with 60 analyses per run). All 39 that came from a search were first, second or third in one. All 40 became recommendations.
- **1,060 found projects were never analyzed.** Two of the five runs came 7 and 10 minutes after another one, asked the same 20 questions
  and analyzed nothing new.
- **The fewer skills, the fewer searches.** Searches sent, of 20 possible:

| Developer | Searches |
|---|---|
| only HTML and CSS | 0 |
| skills named only in a README | 0 |
| one language | 2 |
| one language and one framework | 4 |
| Docker, Kubernetes, shell | 10 |
| the local profile | 20 |

**P1: gaps in what the app does or promises today**

- **Never end with no search at all.** Someone with only HTML and CSS in their repositories gets no search, and then reads "They appear as more
  candidate projects are analyzed", which will not happen. This is a typical beginner, for whom the app is made. Two steps: say what is
  missing and link to the learning goals (one goal is enough for a search; no ranking change), then search with what is there†:
  HTML and CSS as languages when there is nothing else.
- **Use the searches that are left over†.** One language gives 2 of 20 searches, so at most 60 projects before filtering. Fill up with what already exists:
  the lower star ceiling next to the full one instead of in turns, and the same search limited to projects with beginner issues (next group).
- **Search for the names projects really use†.** For Node.js the app searches the topic `node`, but most projects use `nodejs`: 348 against 2,002
  projects (TypeScript, 20 to 9,999 stars, changed since July). Changing it is one line. Then compare the other names once: about 130
  skills and 16 interests, one small question per spelling. `openai-sdk`, for example, finds 3 projects.

**P2: clear value**

- **Keep some places for projects never looked at†.** A full run could analyze, say, 10 finds beyond the kept ones, others each time. The good ones come back
  by themselves: `stored_match` already ranks everything that was analyzed and adds the best 10. So the list improves with every run instead of
  repeating GitHub's first three. Costs about 5 requests per project. Which ones to take cannot be guessed from topics (see
  below), so take them by place in the search.
- **Search for beginner issues instead of a bare language†.** `language:Python` matches 89,447 projects with 20 to 999 stars and returns the 30 nearest to
  999. With `good-first-issues:>0` 3,385 are left, and all 30 returned have a license. It is the only search that asks for what
  the app is about. The idea is in §6 already; the language search is the place to start, because it says least about the developer.
- **Take turns with the skills†.** Only the 4 strongest skills are searched, in every run. The local profile has 17 more with a confidence of 0.5 or
  higher (Playwright, pytest, Celery, Redis, …) that are never asked for. Keep the first two and change the others from run to run. Finds
  of the run before lose their record then, which spoke against changing star ranges; `stored_match` now softens that, so check it first.
- **Show what was searched for.** The card says "40 candidate projects found". Add, on request: "Searched for Python, TypeScript, Django, AI, …;
  17 of 585 results had no license", and say so when GitHub refused a search or answered only in part (recorded today, never shown). The
  person sees why the list looks as it does, and can hide a skill or set a goal. No ranking change.
- **Report what became of the finds.** `discovery_report` ends at "recorded". Add per kind of search: analyzed, recommended, average place, saved,
  hidden. On the local data topic searches have the lowest average score (0.53, 6 projects) and skill searches the highest
  among searches (0.61, 16). Too little to act on, but this is the number a change of shares needs (§12). No ranking change.

**P3: larger bets and small extras**

- **Other projects of the same organization†.** Someone whose pull request was merged in one project knows its rules and people. One search per
  organization (`org:name`), with an honest reason: "Same organization as X, where you contributed". Only for organizations,
  not for persons, and at most two.
- **Two skills in one search†.** `topic:django topic:react` finds few projects, but ones that fit both. Not measured yet. A use for searches that are left over.
- **Do not repeat a search just made.** When the plan is the same as an hour ago, go straight to the pool. Saves 20 requests and the wait after a second
  Refresh. Small gain, since GitHub's limit is not reached today.
- **Try a plan without storing anything.** `preview_discovery --user-id N` shows the planned searches, and with `--ask` how many projects each one finds and
  how many are new. Every idea marked † here needs this comparison; the numbers above came from throwaway scripts.

Suggested order: judge K-8, the text for "no search" and `nodejs`, then the report and the preview, then the rest.

Considered and left out:

- choosing what to analyze by shared topics: rejected on 2026-12-29 (correlation with the score 0.12 over 374 projects). Checked again on
  the 40 recommended ones: 0.07;
- raising the local limit of 40: a local setting for quick runs, not the app's default;
- asking GitHub for licensed projects only: 17 of 585 results have none, so little is lost;
- a topic search for `web-development` instead of `web`: with Python it finds 15 projects instead of 147;
- more pages per search, sorting by last update: rejected on 2026-12-29;
- learning from saved and hidden projects: no feedback is stored on the local profile, and it is planned after the MVP;
- already listed elsewhere: lists in the pool (§11), shares and bands (§12), upstream dependencies, similar and starred projects (§6).

## Module `keyword_search`: open ideas

Explored 2026-12-31 (v0.12.88) from the code (`services/keyword_search/`, the search page), the spec `keyword-search`, the designs of its
three changes, the local database (read only) and about 20 answered questions to GitHub's search. **No search is stored locally and there is no
search job**, so nothing here comes from use: make a few real searches before choosing. Not reviewed yet, and none has an
OpenSpec change. None changes the ranking; the recommendations stay as they are.

What was found, with the search plan of someone who knows Python, TypeScript and JavaScript (counted by hand from GitHub's answers):

- **Only 20 projects are looked at, and the page does not say so.** For "kubernetes" 100 different projects of the first pages have a license and a
  language. The first 20 are analyzed. The page tells how many of these fit, not that there were more.
- **A search takes about a minute** (51 s in the one measured on 2026-12-26), then the next one has to wait until 5 minutes after the start.

**P1: gaps in what the app does or promises today**

- **"ci/cd" is not a project.** Any text of the form `word/word` is looked up as a project. "ci/cd", "ui/ux", "pub/sub" and "tcp/ip" get "No public
  project named ci/cd was found", and five minutes of waiting. When GitHub knows no such project, search for the two words instead and say
  so. An address (`github.com/…`) stays a project.
- **Say why a project does not fit.** "encode/httpx does not match your public profile" is the whole answer to a check of one project, although every
  match is explained. The analysis has just read the facts: "It uses Rust and C. Your profile has Python, TypeScript, …". The same for the
  projects left out of a keyword search: a closed list with name and main technologies instead of only a number.
- **Say how much was looked at.** "20 of 100 projects found were checked." The run knows the number already, except for how many of them pass
  the filters. Without it, "No project matches your profile" sounds like an answer about all of GitHub.

**P2: clear value**

- **Check the next 20.** The same keyword always gives the same first 20. A button continues with the ones after them and adds to the list. The found
  projects must then be kept with the search, not only the chosen ones. A wait of 5 minutes stays.
- **Do not count what is already known.** The limit of 20 exists for GitHub's requests (about 15 per new project), but projects with fresh data
  cost none and take a place all the same. Count only those that need an analysis, with a second limit for the total.
- **Understand names of technologies.** "go" is searched as a word: the first four hits are all called "go", and in the user's own languages the
  results include `nodejs-goof` and `goGreen`. The catalog knows that Go is a language: search `language:Go`, and a topic for a framework. "R" and "C" are refused
  today, because a keyword needs two characters. The text on the page should say how the word was understood.
- **From a search to a learning goal.** Someone who searches "rust" without Rust in the profile mostly sees projects that also use what they know, and
  the rest is left out. Offer: "Rust is not in your profile. Do you want to learn it?" with a link to the learning goals. A
  goal counts in the ranking, so the next search shows Rust projects. Needs the idea above.
- **A shorter wait for small things.** A check of one project costs up to 12 requests, a search about 300, both start the same 5 minutes. A typo does too:
  "kuberentes" finds 3 projects. Count the wait by what was used (`github_usage` has the number). One rule for all was chosen on
  purpose (`search-one-project`, D6), so change it only if people run into it.

**P3: larger bets and small extras**

- **First answers at once.** Search the projects already stored (name, description, topics) and show the matches while GitHub is asked. Small gain today: of
  the analyzed projects 3 fit "kubernetes", none "static analysis", 21 "testing". Grows with every user and every run.
- **Start from where the user is.** A link "Find more like this" on a technology or topic of a recommended project that fills in the search
  field, and an address to share or bookmark (`/app/search?q=…`) that fills it in but never starts a search by itself.
- **Accept what people paste.** `git@github.com:owner/name.git`, `owner / name`, quotes, "rust, cli" and "web & mobile" are all refused with the
  same sentence. Clean up what is clear, and name the character that is not.
- **Search issues, not projects.** GitHub can search open issues with a label and a word ("good first issue" and "parser"). It answers "what can I do
  about parsers" directly, and only the projects of the hits need an analysis. A second kind of search with its own rules, so later.
- **The last keywords as buttons.** A new search replaces the last one, results included. Keeping five keywords (not results) makes repeating easy. They
  are user data: on the privacy page, deleted with the GitHub data.

Suggested order: the three P1 together (texts and one rule), then a few real searches, then decide about P2.

Considered and left out:

- letting the keyword change the order: the spec says that the profile decides, and a second order would have to be judged;
- adding results to the candidate pool: a ranking change, refused twice; following a keyword is listed in §1;
- keeping the old results until the new ones are there: decided in `github-keyword-search` (D5), so that results always belong to the keyword shown;
- "Did you mean …?" for typos: needs a dictionary; three results or an empty list show the typo;
- synonyms ("k8s" for "kubernetes"): the catalog has aliases, so it comes with "Understand names of technologies";
- a page for each result: a non-goal of `act-on-search-results`.

## Module `matching`: open ideas

Explored 2026-12-31 (v0.12.88) from the code (`services/matching/`), the open changes of K-9, the local database (read only: one developer,
40 recommendations, 377 analyzed projects) and trial rules on `benchmark-v1` in memory. No holdout was used. The stored recommendations are older than the issue
rules of K-9. Not reviewed yet, and none has an OpenSpec change. † changes the ranking, so the rules for ranking changes apply.

What was found:

- **The less is known about a project, the better it fits.** `skill_match` is the known share of a project's technologies, weighted by confidence. A
  project with one known technology gets almost full marks. By number of technologies:

| Technologies found | Projects | Average `skill_match` |
|---|---|---|
| 1 or 2 | 16 | 0.88 |
| 3 to 5 | 63 | 0.69 |
| 6 to 10 | 145 | 0.60 |
| 11 or more | 153 | 0.52 |

- 14 of the 16 thin projects are "Strong" (without counting issues). For the local developer, "only Python" gives 0.99, and Python, Django and pytest
  together 0.89, although the profile has all three.
- **`skill_match` decides half of the order** (51% of the differences in score on the real list). Language adds 11%, issue fit 10%, all others 3 to 8% each.
- **The benchmark hardly shows such things.** Its projects have 3 technologies in the middle, real ones 9. Halving the weight of test and lint tools, or
  weighing technologies by rarity, moves NDCG@10 by less than 0.003.

**P1: gaps in what the app does or promises today**

- **Do not reward knowing little†.** Add a small constant to the total that is divided by, so one technology alone cannot give full marks. Tried in
  memory:

| Added | NDCG@10 | Thin projects in the first 40 of 377 | "Strong" in total |
|---|---|---|---|
| 0 (today) | 0.9661 | 5 | 195 |
| 0.5 | 0.9743 | 0 | 146 |
| 1 | 0.9737 | 0 | 125 |
| 2 | 0.9667 | 0 | 82 |

  With 0.5, 14 of the first 40 change. The gain in NDCG alone proves little (many random changes gain as well, see module
  `evaluation`), but here the reason is clear and the real list agrees. One new value in `params`. It also makes "Strong" rarer, which §4 asks for.
- **Say when a match rests on little.** The same project shows "Strong" with one technology as its reason. A line "Only one technology is known
  of this project" is honest and changes no order. Useful at once, also before the idea above is judged.
- **Goals should reach the issues†.** Someone who wants to learn Rust gets Rust projects, but an issue that names Rust counts as naming nothing the user
  knows. Of the six cases tried, the four without both a "good first issue" label and an estimated difficulty stay below the minimum. It was
  left out because the text says "which you use" (`learning-goals`, decision 2). A text of its own solves that: "Mentions Rust, which you want to learn".
  After K-9, and before `learning-goals` is archived if possible.

**P2: clear value**

- **Compare packages directly†.** Of the 106 packages in the user's own projects 81 are not in the catalog and count for nothing. 247 of the 377 projects share at
  least one of them, 125 three or more. Common ones say little (`prettier`, `requests`), rare ones a lot: `respx`, `factory-boy`,
  `django-filter`. Weigh by rarity among stored projects, and give an exact reason: "You both use respx and factory-boy". Unlike the catalog
  this needs no upkeep. First step without ranking: show the shared rare packages on the project page.
- **Benchmark projects like real ones.** Give the invented projects 6 to 13 technologies, as half of the real ones have. Without that, no idea
  about technologies can be told apart from chance. Part of the change `longer-benchmark-pools` (module `evaluation`).
- **Finer interests†.** The interest signal has only 4 different values on the real list. "AI / machine learning" alone fits 143 of 377 projects, because `ai` and `llm` are
  everywhere. Weigh an interest by how rare it is among the stored projects, the same way as packages.
- **Rules that must always hold, as tests.** For example: one more technology that the user knows never lowers a match; a higher confidence never
  lowers it; the order of the data does not matter. Random data finds the exceptions. The first rule fails today and would have
  shown the finding above. Decide on purpose which ones hold.

**P3: larger bets and small extras**

- **Related technologies†.** Someone with Flask can work on FastAPI, someone with Jest on Vitest. Give a small part of the confidence to named
  neighbors, with the reason "Similar to Flask, which you use". Pairs by hand in the catalog, about 20 to start with.
- **Fewer words for one fact.** "Mentions Python, which you use" was the reason for 37 of 100 recommended issues, mostly in Python projects, where it
  says nothing. Count a technology of an issue less when it is the project's main language†. Look again after K-9, which changes these rules.
- **Explain one place.** `explain_match --user-id N --repository owner/name`: every signal, its value and what it adds, also for a
  project that is not in the list. Today this needs a script. For the owner only, since scores are never shown to users.

Suggested order: the honest line, the rules as tests, then the first P1 with better benchmark projects and a fresh holdout. Goals and issues after K-9.

Considered and left out:

- a limit on the total (at most 3 or 4 technologies count): NDCG stays at 0.966, but 270 to 293 projects become "Strong" instead of 195;
- leaving HTML and CSS out of the language share: NDCG falls to 0.922, because beginners know mostly these. No real project has more than half of it;
- less weight for test and lint tools: 11% of the matched weight, no clear effect on the benchmark (0.9655 to 0.9691);
- topics of the user's own projects compared directly: 9 are outside the catalog, and only 14 projects share one;
- more packages in the catalog: belongs to `profiling`, and comparing directly makes most of it unnecessary;
- already listed elsewhere: rarity of catalog technologies, age of skills, variety (§1), signals of success (§2), label limits (§4).

## Module `ranking`: open ideas

Explored 2026-12-31 (v0.12.88) from the code (`services/ranking/`: score, reasons, list, freshness, activation), the specs, the local database
(read only: one developer, 40 recommendations, 377 analyzed projects) and trial rules on `benchmark-v1` in memory. No holdout was used. The
signals themselves are in the module `matching`. Not reviewed yet, and none has an OpenSpec change. † changes the ranking.

What was found:

- **The order is steady.** With every weight changed at random by up to 20% (1,000 times), 9.3 of the first 10 stay on average, and the first
  project stays first in 99% of cases. So small changes of weights are not worth the effort.
- **The list is not.** 34 of the 40 projects entered on 2026-12-29, in one day (new search rules may be part of it). As many or nearly as many must have left, without a word.

**P1: gaps in what the app does or promises today**

- **Count all matching issues in the reason.** The card says "5 open issues mention technologies you use" when more do: only the
  best 5 are kept, and the text counts those. In 16 of 29 projects there are more, up to 40 (counted with today's rules on stored issues). The right
  number is stored already (`matching_issue_count`) and shown on the project page. How many of all name a technology must be
  counted too. Text only, the signal stays as it is.
- **Give rules a version, not only weights.** Every recommendation names the configuration that made it, but the rules in the code change under the same name:
  three new issue rules (K-9) and the learning goals all run as `v2-deterministic`. `feedback_report` counts results of old and new rules as one,
  and lists are made again only when something else changes. A number in the code, raised with each change of the rules, stored with the
  job and compared by the freshness check. Settings shape a result too (`EVIDENCE_WEIGHTS`, `LEARNING_GOAL_CONFIDENCE`, `RECOMMENDATION_MIN_SCORE`,
  `ACTIVITY_THRESHOLDS`, `ISSUE_DIFFICULTY`): a short fingerprint of them can go into the same place (from the module `config`). It
  only shows that something changed: new evidence weights still need `reanalyze_profiles`.

**P2: clear value**

- **Decide what "nothing known" means†.** A project without a known interest gets 0 for it, like one that does not match. That concerns 106 of 377 projects, and
  only 1 of them is in the first 40. Leaving the signal out for them, with its weight shared among the others, raises NDCG@10 from 0.966 to 0.974, but
  then 24 of the first 40 have no known interest, which is too many. 98 of the 106 do have topics, only none that the catalog knows. So the answer is
  in between: a small neutral value, or first more topics in the catalog. Needs judging on a real list.
- **Say what left the list, and why.** New projects have a mark, but one that left is gone, unless it was saved. An old link says only "This recommendation no
  longer exists". Keep the last 20 or so with a date and a reason the app knows: not found any more, archived, no longer a match, or replaced by better ones.
  A small section "Recently left your list" with a Save button. Public project data linked to the user, so: deleted with the GitHub data, and on the
  privacy page.
  "What changed since the last list" was removed in the review of 2026-12-30, because saved projects say why they left. New since then: 34 of 40
  changed in one day. So decide this one again on purpose.
- **Reward the third issue less than the first†.** A project reaches the full issue signal with about four good issues, and 11 of 29 projects have it. So
  the signal no longer tells them apart. One very fitting issue is what a newcomer needs: count the best one most. After K-9.
- **Show the effect on users before activating.** `activate_scoring_config` asks only the benchmark. `preview_config` can already show what
  changes in one stored list. Print for all users together before the switch: how many projects enter and leave, how many labels change. Totals only,
  no names, and no veto.
- **Tests that read like sentences.** A page of reasons for all kinds of evidence (one language, only goals, 1 and 40 issues, no topics, HTML first),
  checked in as text and compared by a test. A change of wording is then visible in the pull request, and mistakes such as the one about 5 issues
  stand out.

**P3: larger bets and small extras**

- **One place for something different†.** Among the first 10, one project from outside the usual pattern: another language, a rare topic, a size not yet
  in the list. Marked as such: "Something different". Not the same as variety (§1), which avoids repeats. Needs feedback to know whether anyone wants it.
- **Compare two projects.** "Why is this one above that one?" as words, from the same reasons side by side, for two saved projects. Helps to
  decide between them. No numbers.
- **Undo an activation.** `activate_scoring_config --back` returns to the version before, taken from the audit entry. Today it takes `--force`, a
  reason and the right name, at a moment when something is going wrong.

Suggested order: the issue count (small, wrong today), the version of the rules (before K-9 is judged, so that old and new can be told apart), then what
left the list.

Considered and left out:

- hiding the framework signal for projects without a framework: NDCG falls to 0.958. 13 such projects are in the first 40 anyway;
- keeping projects in place when scores are nearly equal: 12 of 39 neighbors are less than 0.005 apart, but the test above shows little movement;
- finding better weights by trying many: the order hardly reacts, and the benchmark rewards chance (module `evaluation`);
- a reason for what does not fit: reviewed and removed on 2026-12-30 (module `recommendations`);
- a cap per owner, label limits, time decay: listed in §1 and §4;
- making each list from only the changed projects: ranking all 377 takes about half a second.

## Module `features/recommendations`: open ideas

Explored 2026-12-31 (v0.12.88) from the code (list, filters, card, project page), the spec `recommendations-view`, §18, and the local database (read
only: one developer, 40 recommendations). The pages were not opened in a browser. Not reviewed yet, and none has an OpenSpec change. None changes the
ranking. How it should look is decided in §18; these ideas are about what is shown.

What was measured on the 40 recommendations:

- 13 cards have more than 8 technologies. On 11 of them technologies **of the user** are cut off, 45 in total and up to 15 on one card. On 10 of
  these, technologies the user does not know are shown in their place.
- The filter "JavaScript" gives 22 projects, but in 18 JavaScript is less than 5% of the code. Python: 1 of 27.
- "Next.js" and "Spring" give nothing, "Go" gives 1. These choices are offered to everybody.

**P1: gaps in what the app does or promises today**

- **Show the user's own technologies first.** A card shows the first 8 by use, and dependencies all count the same, so the alphabet decides. Put the
  highlighted ones first, then the others, and end with "+7 more" when some are missing. Today nothing says that the list is cut. One sort in
  `TechnologyChips`; search results and the sample page gain as well.
- **A language filter that means the language.** Any trace counts today: a small script in a Python project makes it a "JavaScript" project. Count a
  language from a share of the code, for example 10%, or when it is the main one. The spec says "repositories with code in that language", so the spec
  changes too.
- **Never offer a filter that finds nothing.** Show the number of projects behind each choice ("Django (4)") and leave out those with none. The numbers must follow the
  other filters, otherwise two choices together still end at zero. At most 50 rows per user, so one small query is enough.

**P2: clear value**

- **Say how many.** The list never says "40 projects" or "7 of 40 match these filters". The answer already has the number (`count`).
- **Mark what was opened before.** With 40 cards it is hard to remember which ones one has read. Views are stored already, for the report only. A quiet "Opened
  on 29 December" on the card. New use of stored data, so say it on the privacy page.
- **Do not move the list while someone reads it.** A background refresh of a project can lead to a new generation, and an open list is then replaced at once.
  Cards change places under the reader's eyes. Show "Your list was updated" with a button instead. At a page change it updates by
  itself, as today.
- **Go on to the next project.** The project page has only "Back to recommendations". Add "Next" and "Previous" in the order of the list and its filters.
  After hiding a project, too: offer the next one instead of the list.
- **Two missing filters.** "New" (34 of 40 after the last refresh) and "Has matching issues" (27 of 40). Both are on the card already.
- **Mark what the user wants to learn.** Technologies from a learning goal look like unknown ones, because only shown skills are highlighted. The reason below says
  "which you want to learn". Use the same words on the chip.
- **Say how old the facts are.** "From GitHub" shows stars, activity and issues without a date. One line "Read from GitHub on 29 December" from the time that
  is stored anyway. Matters most when refreshing fails for days.

**P3: larger bets and small extras**

- **README with paragraphs.** The excerpt is clean text, but all line breaks are removed: up to 1,500 characters in one block. Keep the paragraphs, and show 400 characters
  with "Show more".
- **First steps on the project page.** From facts the app has: read the contributing guide, copy the clone address, start the dev container (if found), pick one of these
  issues. A list of links, no promise that it works.
- **Keyboard.** `j` and `k` for the next and previous card, `s` to save, `h` to hide. For people who go through 40 cards. Must be possible to turn off
  (accessibility rules for single keys).
- **Take the list along.** "Copy as text" for the saved or filtered list: name, address, reasons. For a note, a mentor or a study group.
- **Split the test file.** `recommendations.test.tsx` has 1,162 lines for list, card and page. Split it by page before the revamp (§18) changes all three.

Suggested order: the technologies on the card (smallest, visible on every fourth card), then the three filter ideas together, then the numbers.

Considered and left out:

- hiding filters in one menu, new card layout, phone width: decided or planned in §18;
- choosing the order of the list, a history of lists, showing a score: reviewed and removed on 2026-12-30 (module `recommendations`);
- several values per filter ("Python or Go"): the list has at most 50 projects, and the numbers above serve the same wish;
- comparing two projects: listed in the module `ranking`;
- endless scrolling instead of pages: "Back" returns to the right page today, which would be harder.

## Module `features/issues`: open ideas

Explored 2026-12-31 (v0.12.88) from the code (list, issue page, their endpoints), the specs `issue-list` (still in its change) and `issue-matching`, and the
local database (read only: one developer, 100 recommended issues in 27 projects). The pages were not opened in a browser, and no feedback event is
stored, so nothing here comes from use. The stored issues were chosen by the rules before v0.12.87: count again after the next generation. Not
reviewed yet, and none has an OpenSpec change. None changes which issues are recommended; † changes their order on the page. How it should look is
decided in §18.

What was measured on the 100 issues:

- The filter "Technology" offers 34 skills of the user. 21 of them give nothing, 3 give one issue.
- For 97 the reason in the list is "Mentions ..., which you use", and for 37 it is exactly "Mentions Python, which you use".
- 47 have no known type and 67 no estimated difficulty, so many entries differ only in title and project.
- 30 were opened more than a year ago. The list shows no date.
- The first page of 20 holds issues of 7 projects only, once five of one project in a row.
- 64 descriptions contain code blocks and 68 headings, shown as raw Markdown signs. 4 are cut at 10,000 characters, and the page does not say so.

**P1: gaps in what the app does or promises today**

- **Never offer a filter that finds nothing.** Show the number behind each choice ("Django (9)") and leave out those with none. The same idea as in the module
  `features/recommendations`: build it once for both lists.
- **Say when a description is cut.** One line at the end: "The description is longer. Read the rest on GitHub." The missing part may hold the steps that matter.
  Needs a flag from the server, because the browser does not know the limit.
- **A way on when an issue is gone.** After a refresh the page says "no longer among your relevant issues", also while somebody reads it, and the text disappears.
  It does not say whether the issue was closed or only replaced by a better one, and has no link to GitHub or back to the list. Keep the text that is
  already loaded, with a note above it. For an old link: say "closed" only when that is known.

**P2: clear value**

- **An entry that helps to choose.** Show the date it was opened, the number of comments and the inviting label ("good first issue"). All of it is stored, and today one
  click per issue away. With "Mentions Python" on every third entry, the reason alone does not help.
- **Mix the projects†.** At most two issues of one project in a row, then the next project. The design of `issue-list` accepted the runs "at first" and calls mixing a ranking
  decision, so decide it after K-9.
- **Filter by project match and by "nobody is on it".** "Strong match" is on every entry already. The second one leaves out issues with a known offer or open pull request. Its
  text must stay careful ("without a known offer"), because only a sample is read.
- **Say how many.** "13 of 100 issues", as proposed for the list of projects. The answer already has the number.
- **Go on to the next issue.** "Next" and "Previous" on the issue page, in the order of the list and its filters. One component for issues and projects.
- **Show code as code.** Turn only code blocks and headings of the description into elements, everything else stays plain text. No HTML from GitHub, no pictures and no links, so
  the safety rule stays. The spec says "plain text" and must be changed. Written by hand it is small; a Markdown library is a new dependency.

**P3: larger bets and small extras**

- **"I have one hour."** One button that shows a single issue, with "Another one". For people who are lost in a list of 100. Uses the list as it is.
- **Remember what was opened.** Mark issues whose GitHub page was opened. The event is stored already. Together with the same idea for projects, and named on the privacy page.
- **Where the technology was found.** The server already sends whether it was the title, a label or the text, and the page ignores it. 139 of 155 finds come from the text, the
  weakest place. "Mentioned in the description" is more honest than a plain chip.
- **Remove what says nothing.** "State: Open" is on every issue page, because closed ones are never shown. Use the place for "Read from GitHub on ...".
- **A copy button for a branch name,** such as `fix/123-short-title`. Small, only for the browser, no promise.

Suggested order: the cut description and the page of a gone issue (small), then numbers in the filters for both lists together, then the entry. Mixing projects last.

Considered and left out:

- a filter by difficulty: decided against in `issue-list` (unknown for most, here 67 of 100);
- hiding an issue: specified as `hide-issue`, waits for K-9;
- saving or following an issue, a ready-made first comment: left out in the module `issues`;
- a text search over the issues: 100 titles, and the browser can search a page; look at it again when pages hold more;
- more than five issues per project: decided in `issue-list`, one large project would fill the list.

## Module `features/feedback`: open ideas

Explored 2026-12-31 (v0.12.88) from the code (Save, Dismiss, the undo notice, the page "Saved and hidden projects"), its tests, and the spec
`recommendation-feedback`. What the server stores was explored on 2026-12-29 (module `feedback`); ideas removed there are not repeated. The
local database still holds no save, no hidden project and no event, so nothing here comes from use. The first two findings were confirmed later the same day in a
browser with invented data. Not reviewed yet, and none has an OpenSpec change. None changes the ranking.

What was found:

- The notice with "Undo" and the reasons stands above the list and does not follow the page. After hiding the tenth card it stood 2,133 px above the
  window, and it is gone after 10 seconds.
- After hiding, restoring or removing, the button with the keyboard focus disappears, and nothing sets the focus again. The profile page does this for
  hidden skills (`HideableEntries`).
- The button says "Dismiss", everything after it says "Hidden", "hide" and "Restore".
- All 40 projects of the pool are in the list. A hidden one leaves a gap until the next search finds others.

**P1: gaps in what the app does or promises today**

- **Put "Undo" where the eyes are.** Show the notice in the place of the hidden card, or fixed at the bottom of the window. Otherwise the undo and the reasons are offered to nobody who
  scrolled. Check the result at laptop and phone size.
- **Do not lose keyboard users.** After hiding, move the focus to the notice; after its end, to the next card. On the saved page, to the next entry or the heading. Follow
  `HideableEntries`.
- **Do not take the notice away while it is used.** The 10 seconds run on while somebody reads the four reasons or has the focus inside. Pause while the pointer or the focus is
  in the notice, and add a "Close" button. Accessibility rules ask for more time or a way to stop it. The spec fixes the 10 seconds, so it changes too.

**P2: clear value**

- **Undo for more than the last one.** Hiding a second project replaces the notice of the first. Going through a list means hiding several in a row. "3 projects hidden" with
  "Undo last" and a link to the hidden projects.
- **One word for one thing.** "Hide" on the button, as everywhere else. Tests and browser tests look for "Dismiss", so change them in the same step; do it with the
  new cards (§18).
- **Say what a reason does.** The question "Why? (optional)" makes people expect that the list learns from it. It does not. Add "Helps to improve ContribFinder, does not change your list".
- **Say that hiding also removes the save.** A saved project that is hidden leaves the saved list without a word. Undo brings it back, but only who knows it will look.
- **Back to where one came from.** A project opened from the saved page leads "Back to recommendations". Pass the origin, as the issue list does.
- **Say when hiding thinned the list.** After many hidden projects: "You hid 12 projects. Refresh looks for new ones." Today the list only gets shorter.
- **What is new in a saved project.** "2 new matching issues since you saved it", "became inactive". Saving is a wish to come back, and today nothing gives a reason to. The matching
  issues are stored; missing is which ones the user has seen. The step before notifications (roadmap).

**P3: larger bets and small extras**

- **Take a reason back.** One can change a reason, but never return to "No reason given". Needs a small change of the endpoint.
- **Numbers in the headings.** "Saved projects (7)", "Hidden projects (12)", and in the link on the dashboard. The lists load in pages without a total, so the server must send it.
- **Saved page in two parts.** "Can start now" (recommended or matching, with open issues) before "Waiting" (nothing open, inactive). Only useful with more than a few saves.
- **Tidy the test file.** `feedback.test.tsx` has 1,581 lines and also tests the pipeline status, the privacy page and the deletion of data. Move those to their features before §18 changes the
  pages.

Suggested order: the three P1 ideas as one change (they touch the same component), with the two missing texts in it. "One word" with §18.

Considered and left out:

- hiding an issue: specified as `hide-issue`, waits for K-9 (module `feedback`);
- a next step for each reason, going through the list one by one, notes and folders, thumbs up and down: left out in the module `feedback`;
- copying the saved list as text, keys for Save and Hide: listed in the module `features/recommendations`;
- asking before hiding: the undo is the better answer, and the spec wants one click;
- a reason for saving: "why did you save it" asks for work and helps nobody yet.

## Module `features/search`: open ideas

Explored 2026-12-31 (v0.12.88) from the code (search page, its texts and tests, the endpoint) and the spec `keyword-search`. What a search looks for and
what it says about the finds is in the module `keyword_search`; this section is only about the page. No search is stored locally and the page
was not opened in a browser, so nothing here comes from use. Not reviewed yet, and none has an OpenSpec change. None changes the ranking.

What was found:

- A search takes about a minute (51 s in the one measured). During this time the page shows one sentence that stays the same for most of the time. A refresh of the
  profile shows "12 of 40" and follows in the title of the tab; a search does neither.
- The page never says that the next search has to wait 5 minutes. One learns it from the refusal.
- Three texts tell the user to do something without offering it: "You can restore it from your hidden projects" (two texts, no link) and "Search again" (no button,
  and after a reload the field is empty).
- A result does not say that the project is already among the recommendations.

**P1: gaps in what the app does or promises today**

- **Show how far the search is.** "Analyzing the projects found: 12 of 20". The project rule says that a long step gets its numbers in `job_progress.py`, and this one was left out.
  The total is stored, the finished ones are not: the run must record them. Add "You can leave this page", which is true today and said nowhere.
- **Say the waiting time before, not after.** Next to the button: "Next search possible after 14:05". A typo costs a minute of searching and the rest of the
  five minutes, so people should know before they press. The server must send the time, because the browser does not know the limit.
- **Texts that lead somewhere.** A link to the hidden projects where they are named, a link to the matching recommendation, and "Search again" as a button that uses the last
  keyword. Fill the field with the last keyword after a reload.

**P2: clear value**

- **Say "Already in your recommendations".** With a link to the project page, which has much more: all reasons, activity, the issue pages. Today the same project looks like a
  new find. One more join in the answer.
- **Stop a search.** A button "Cancel" while it runs. Whoever sees the typo after two seconds has to wait for the end. The status "cancelled" exists and has a text, but
  no user can cause it. Decide what happens to the waiting time.
- **Start from what one knows.** Before the first search and after an empty result, offer keywords as buttons that fill the field: interests, learning goals and the strongest skills of the
  profile. "Try another keyword" alone leaves people with an empty field.
- **The same facts as on the dashboard.** Setup ("CI · tests"), "Many issues are written in Chinese" and "You contributed here before" are on the cards of the recommendations, but not on
  results. All three are stored data. One shared card for both lists would keep them equal; best with §18.
- **Tell a hidden tab that the search is ready.** The tab title already does this for a refresh. Asking stops in a hidden tab today, so use the slower interval of the other
  statuses (`pollInterval`).

**P3: larger bets and small extras**

- **Search from the dashboard.** The field in the list ("Search your matches") finds only recommended projects. When it finds none, offer "Search GitHub for 'parser'" with the
  word filled in. Two searches exist, and people will not know the difference.
- **Say when results are old.** "Your profile changed since this search" after a refresh, a new goal or a hidden skill, with "Search again". The labels are from the day of the
  search.
- **Check the input while typing.** The rule (2 to 100 characters, 5 words) is only told after sending, with one sentence for every mistake. The server stays the judge.
- **Explain the two uses.** One paragraph of five sentences stands above the field. Two short lines with an example each ("a topic: static analysis", "one project: encode/httpx"), the rest
  behind "How it works".

Suggested order: the three P1 as one change together with "Say how much was looked at" (`keyword_search`), then "Already in your recommendations".

Considered and left out:

- an address with the keyword, the last keywords as buttons, accepting pasted text: listed in the module `keyword_search`;
- keeping the old results until the new ones are there: decided in `github-keyword-search` (D5);
- filters and pages for the results: at most 20;
- the undo notice after hiding, which is easy to miss: the same component as on the dashboard (module `features/feedback`);
- a page for each result: a non-goal of `act-on-search-results`; the link to an existing recommendation is enough.

## Module `features/sample`: open ideas

Explored 2026-12-31 (v0.12.88) from the code (page, its content, `services/evaluation/sample.py`, the sign-in page), the spec `sample-page`, the design of its
change, and by ranking the six invented developers of `benchmark-v1` in memory. The page was not opened in a browser. Not reviewed yet, and none has an OpenSpec
change. None changes the ranking. The page has one job: help a visitor decide whether to sign in.

What was found:

- **The "Good match" of the sample is a bad one.** `airflow-providers-x` is shown to a Django developer as "Good match". The grade of this project in the
  benchmark is 0, not relevant. It shares only Python. Three of the four other good matches have grade 1, and `django-tasks-lite` (strong, grade 2) is not shown at all.
  For the other developers the same rule picks a good match with grade 1 or 2.
- Three of the five cards say "1 open issue mentions technologies you use, including 1 feature issue" (or "documentation issue"). One issue "including" one
  issue reads like a mistake. Real users get the same sentence.
- The reasons say "your profile" and "your repositories", while the page speaks about somebody else ("The developer", "Their matches").
- Five of six invented developers could be shown today. The beginner cannot: the rule finds no good match after the first three.

**P1: gaps in what the app does or promises today**

- **Show a good match that is one.** Take the best good match that the benchmark does not grade 0, here `flask-auth-kit`. The ranking stays honest, only the choice of
  examples changes. Say so in the code, and let a test check it. The weak "Good match" itself is a real finding about the labels: see "Move the label bands" (§4).
- **Repair the sentence about one issue.** "1 open feature issue mentions technologies you use". In `explain.py`, so real cards gain too; then run `export_sample`. Stored
  reasons change with the next generation.
- **Say who "you" is.** One line before the matches: "The reasons are written to the developer, as you will see yours."

**P2: clear value**

- **Show where a skill comes from.** The page lists eight names. The product's promise is evidence: "Django: 6 repositories, PostgreSQL: 4". The invented developer has
  these numbers. The design left out the skill bars because they open to evidence; a number needs nothing to open.
- **Show one issue.** Finding a project is half of the promise, and the sample shows no issue at all. The benchmark has issues for these projects. One example with type, estimated
  difficulty and reason, below the first card.
- **Choose the developer who is closest.** Buttons "Django", "Frontend", "Rust", "Data", "Go". A visitor who writes Rust learns little from Django projects. About 8 KB
  of text for each, loaded only when chosen. The beginner needs another rule for the choice of matches, and is the most important visitor for "good first issue".
- **Answer the doubts where people decide.** The sign-in page says "We only read public GitHub data. You can disconnect and delete your data at any time", the sample page does not. Repeat it at
  its button, with the link to "What we store" and how long the first result takes.
- **A preview when the link is shared.** The app has no description and no picture for links in chats, and every page has the title "ContribFinder". `docs/social-preview.png` exists already. Only
  useful once the app is hosted. Chats do not run the page's code, so it must be in `index.html`, the same for all pages.

**P3: larger bets and small extras**

- **A second sign-in button at the top.** The only one stands below five cards.
- **Something for signed-in users.** They see "Continue with GitHub" although they are signed in. The page asks the server for nothing on purpose; it could use the identity if it is already known
  and offer "To your matches" instead.
- **Remind after an activation.** `CONFIG_VERSION` in `sample.py` must be changed by hand after `activate_scoring_config`. The rule stands in CLAUDE.md and the README, but the command does not say it. One
  line of output.
- **Explain one match step by step.** "What we saw, what the project needs, why it fits", as three short steps on the first card. A preview of the evidence thread (§18), and a good place to try it
  without real data.

Suggested order: the three P1 as one small change with one new `export_sample`, then the evidence numbers and the text at the button.

Considered and left out:

- trying it with any GitHub name before signing in: builds a profile of people who did not ask, and spends requests for strangers;
- real projects in the sample: they change, and the spec wants made-up ones;
- a tour through the whole dashboard: a non-goal of the change `sample-page`;
- a browser test that opens the page: listed in the module `e2e`.

## Modules `app`, `api`, `routes`, `components`, `lib`: open ideas

The frame of the frontend: query client, session, API client, pages, shared components, formatting. Explored 2026-12-31 (v0.12.88) from the code, the spec
`web-client`, the last build, and in a real browser (Chromium, the built app with invented answers, no backend; window 1280 × 720). Not reviewed yet, and none has
an OpenSpec change. None changes the ranking. Look and layout are decided in §18.

What was seen in the browser:

- **A page can open at its end.** The first visit starts at the top, because the short "Loading…" pulls the page up. When the answer is still stored (5 minutes), nothing does: the
  page "Issues" opened with its heading 1,528 px above the window, a project page (with a long README) 2,105 px above. "Back" returns to the right place.
- **One failed part takes everything away.** When the file of the language chart cannot be loaded, the whole dashboard and the header are replaced by "Something went
  wrong". The same happened with one wrong value in the skill catalog.
- Without a network a page shows "Loading…" and nothing else (watched for 4 seconds; the query library waits for the network and reports no error).
- With a German browser: "40 candidate projects found · updated in dieser Minute".
- After every page change the keyboard focus is on nothing, and the title is always "ContribFinder".
- Fine: no page error, and the dashboard fits a phone 360 px wide without scrolling sideways.

**P1: gaps in what the app does or promises today**

- **Open every page at its top.** The router has a part for this (`ScrollRestoration`): top for a new page, the old place for "Back". Links to a section (`useScrollToHash`)
  and filters must keep their place, so test these too. Also for "Next" in a list, which leaves the reader at the bottom.
- **Keep a failure small.** Catch errors around each block of the dashboard ("Could not show your languages") and around the page inside the header, so that navigation and "Log out" stay. The
  chart comes first: after a new version is installed, its old file no longer exists on the server, so an open tab breaks with certainty. The spec asks only for
  the big error page and would gain a scenario.
- **Tell people and screen readers that the page changed.** Give each page its title ("Issues – ContribFinder") and move the focus to its heading. Tabs, history and bookmarks are all
  called "ContribFinder" today. The title during a refresh (`tabTitle.ts`) must work together with it.

**P2: clear value**

- **Say when there is no network.** "You are offline. The page continues when the connection is back." One line under the header for all pages.
- **One language in one sentence.** All texts are English, but dates and "5 minutes ago" follow the browser. Dates in the user's order are good, words are not. Use English words
  and keep the order of day and month and the 24-hour clock. All in `lib/format.ts`.
- **"Try again" instead of "Please refresh the page".** 12 texts ask for a reload although the app can load the one part again. Detail pages have the button already. One place for it: `Loaded`.
- **Notice a new version.** A tab that is open for days talks to a newer server with old code. Send the version with each answer and offer "A new version is ready. Reload". Matters once the app is hosted.
- **Learn about errors in the browser.** A crash leaves no trace on the server. Send its kind and the page's pattern (never texts, names or addresses with a keyword) to one small endpoint
  with a limit, and show the number, as for server errors. Say it on the privacy page.
- **Make the name in the header a link.** "ContribFinder" leads nowhere, each page has its own "Back to recommendations". Saved projects and the search are reachable only from the list on
  the dashboard. The four links in the header are planned in §18; the name can be a link today.
- **Tell the browser that the page is dark.** The colors change, `color-scheme` is not set, so the browser draws its own parts (scroll bars, lists of a select) for a light page.
  One line in `index.css`. How a select looks open was not checked.

**P3: larger bets and small extras**

- **Load pages when they are needed.** The first file has 164 KB (compressed) with all pages in it, also for a visitor who only reads the sign-in page. Split by signed in or not. Do it after "Keep a
  failure small", because every more file can also fail to load.
- **A limit for waiting.** A request without an answer waits as long as the browser allows. After 30 seconds show the failure with "Try again".
- **Jump over the header.** A "Skip to content" link for keyboard users. Small now, useful with the longer header of §18.
- **"Back" through the pages of a list.** From page 3, "Back" leaves the list instead of showing page 2, because each page change replaces the address. Right for filters, unusual for pages. No
  decision about it was found.
- **Keep these checks.** The browser script of today took a few seconds and no backend: position after a page change, a missing file, no network, phone width. As Playwright tests with invented answers they need
  no seed. Fits the ideas in the module `e2e`.

Suggested order: "Open every page at its top" alone (small, visible every day), then "Keep a failure small", then title and focus together.

Considered and left out:

- a page for unknown addresses, clamping page numbers on the server: listed in §14;
- a rule for 401 per query: listed in §15;
- light and dark switch, new layout, icons in the navigation: §18;
- checking every answer of the server while the app runs: types come from the same schema and CI compares them; a smaller failure (P1) is the better protection;
- using the app without a network: its data comes from the server, and stored copies of a profile on a shared computer are a risk.

## Module `scripts/`: open ideas

Explored 2026-12-31 (v0.12.88) from the code of all runners, their tests, CI, the spec `developer-tooling`, README and CONTRIBUTING, and with a few harmless tries on Windows.
`npm start` was **not** run, because the first run of the new code changes the stored lists that K-9 needs. Not reviewed yet, and none has an OpenSpec change. None changes the ranking.

What was found:

- Stopping is well looked after (records, process trees, three platforms, many tests). Starting checks almost nothing.
- **A stopped PostgreSQL gives silence.** Windows refuses the connection in 10 ms, but psycopg goes on waiting: no output of `migrate` after 45 seconds, tried twice. With a limit of 3 seconds it ended after 3
  seconds with a clear error. `connect_timeout` is set nowhere, so requests of the running app wait in the same way.
- The worker starts as soon as Redis answers. The database is migrated by another runner at the same time.
- To run all local checks of CONTRIBUTING one types eleven commands in three folders.
- A release changes the version in four files and three lock files by hand; `check:version` finds a mistake afterwards. 65 commits so far.

**P1: gaps in what the app does or promises today**

- **Say that the database is not there.** Before `migrate`, try the port with `waitPort` and stop after some seconds: "PostgreSQL does not answer at localhost:5432. Is the service running?" In `backend.mjs`
  and at the beginning of `setup.mjs`, which today installs everything first and fails at the last step. Also give the app itself a `connect_timeout` (a few seconds, in the settings).
- **No second start by accident.** `npm start` in a second window starts a second worker and a second scheduler on the same data, and both schedulers share one state file. Vite takes the next free port
  without an error, where signing in does not work, because the callback address names 5173. The records in `.run/` already know that a stack is alive: say so and stop. Add `--strictPort` for Vite.
- **Work only after the migration.** After an update without `npm run setup`, the worker can run waiting jobs on the old tables for some seconds. Migrate once in `start.mjs` before the other
  runners start. In production the worker refuses such a database; in development it does not.

**P2: clear value**

- **`npm run doctor`.** One look at everything a start needs: Node version, uv, PostgreSQL, missing migrations, WSL and Redis, free ports, GitHub keys filled in (yes or no, never the value). Each line with the
  command that repairs it. Helps outside contributors most.
- **`npm run check`.** All checks of CONTRIBUTING with one command, independent parts side by side, one line per part and the full output only for a failure. `npm run check -- frontend` for one part.
- **Say when the app is ready.** Five programs write into one window, and nothing says "Open http://localhost:5173". One line when Django and Vite both answer.
- **Look at the app without background work.** `npm start -- --no-jobs`: Django and Vite only, nothing refreshed, nothing sent to a worker. Useful before a judging like K-9 and for screenshots. Buttons that need
  a job must say so. Today two windows with `start:backend` and `start:frontend` come close.
- **Load new code in the worker.** Django restarts itself after a change, the worker and beat keep the old code until the next `npm start`, and nothing says so. Restart the worker when a backend file changes
  (only between jobs), or at least print a line.
- **`npm run bump 0.12.89`.** Writes all seven places and an empty CHANGELOG section with the date. Let `check:version` also look at README, CLAUDE.md and the newest CHANGELOG entry.
- **A copy of the database before migrating.** `npm run backup` with `pg_dump` into an ignored folder, and a hint when a migration is waiting. The local data holds judgments and history that cannot be made again. The copy
  holds personal data and encrypted tokens, so keep the newest few and never sync the folder.

**P3: larger bets and small extras**

- **Start on Linux and macOS.** Redis is started only on Windows. Elsewhere the worker waits 60 seconds without a word and then ends the whole stack. Print "Waiting for Redis at ..." and how to start it.
- **New settings in an old `.env`.** `setup` leaves an existing file alone, which is right. Name the settings that are new in `.env.example`, without changing anything.
- **Keep the last output.** After a closed window nothing is left of an error. Write each runner's output of the last start to `.run/`. The logs are cleaned of secrets already.
- **Accepted advisories get old.** `audit-accepted.json` stores a date but never asks again. Report an entry older than 90 days. The list is empty today.
- **A short message instead of a stack trace** when uv is missing: `setup` and `start` print the good advice inside an unhandled error.

Suggested order: the three P1 as one change ("a safe start"), then `npm run check`, which every later change uses.

Considered and left out:

- running the audits or the installs side by side: decided against in batch 53 (SIM3-12, SIM3-13);
- another tool instead of npm scripts (make, just, Turborepo): one more thing to install for a small gain;
- one program that watches and restarts everything: `concurrently` and the records do this well enough;
- starting PostgreSQL as well: it is a Windows service of the user, and other projects may use it.

## Module `apps/frontend/tools/api-types`: open ideas

The tool that turns the server's API description (`src/api/openapi.json`) into TypeScript types (`src/api/schema.d.ts`). Explored 2026-12-31 (v0.12.88) from its setup, the API description, CI, and a script
that compared the calls in the frontend with the description. Not reviewed yet, and none has an OpenSpec change. None changes the ranking or anything a user sees.

What was found:

- The tool itself is in good order: exact version, own lock file, the newest release (7.13.0), 2.3 seconds for a run. CI fails when the committed files are out of date.
- **Nothing connects an address with its type.** `apiFetch<Me>('/auth/me')` is a statement by hand. All 20 calls that name both a fixed address and a type are right today, but a wrong type or a typing error in an address passes the
  type check. The generated list of addresses (`paths`) is used nowhere.
- Error codes are plain text in the description. The frontend compares five of them and looks up more in tables. After a renamed code the user silently gets the general message.
- The separate folder is still needed: the newest tool asks for TypeScript 5, the app uses 6. It takes 42 MB.

**P1: gaps in what the app does or promises today**

- **Let the address decide the type.** `apiFetch('/auth/me')` then returns `Me` by itself, and an unknown address, a wrong method or a wrong body is an error while typing. A few lines of types in `client.ts` around the generated
  `paths`, nothing at run time, no new dependency. Move the calls over one feature at a time. Addresses that are passed on as text (`fetchStatusAndRefresh`, lists with filters) need the most care.
- **Error codes as a closed list.** Declare the codes of the API and of failed jobs in the backend and put them in the description. Then `error.code === 'sync_cooldwn'` is an error, and a new code asks for its words, as
  `DifficultySignal` does already. The backend spreads them over several files today, so a test must keep the list complete.

**P2: clear value**

- **Check the invented data of the tests.** The answers in the frontend tests are plain objects without a type, so they may differ from the real API without any test noticing. `json<Me>(...)`, or `mockFetch` typed by address, once
  the first idea exists. The first run will probably find old data; that is the point.
- **Notice a breaking change.** CI only asks whether the files are current, not what changed. Compare with the version on `main`: a removed field, address or allowed value must come with a new API version (`2.0.0` today). Matters for
  tabs that stay open over an update, and for everybody once the app is hosted.
- **Describe the two open objects.** `contribution_type_evidence` and `detail` of a reason are "anything" in the description, and the frontend guesses the shape (`evidence.ts`). `difficulty_evidence` shows how to do it.

**P3: larger bets and small extras**

- **Hide the generated files in reviews.** `schema.d.ts` has 4,542 lines. One line for it and one for `openapi.json` in `.gitattributes` (`linguist-generated`) folds them on GitHub.
- **Say what each address does.** 21 of 44 operations have no description. Helps whoever reads the API, less the frontend.
- **Look at what nobody calls.** The frontend never asks for `GET /discovery/candidates`. Decide: keep it for looking into things, or remove it with the next API version, together with the old address for removing a save (§15).
- **Notice when the folder can go.** No tool watches this package: Dependabot looks only at GitHub Actions here. Put a note at the next check of the dependencies: "does `openapi-typescript` accept TypeScript 6?" Then the folder, its lock
  file, a CI step and an entry in `NPM_TREES` disappear.

Suggested order: "Let the address decide the type" first, because the test data and the error codes build on it.

Considered and left out:

- a ready-made client (`openapi-fetch`) or generated query hooks: a new dependency for what a few types do, and `apiFetch` holds the rules for CSRF, errors and `keepalive`;
- checking every answer while the app runs: left out for the frame of the frontend, too;
- writing the generated files only while building instead of committing them: the frontend would need Python to build;
- generating on every save: `api:sync` takes seconds and is needed only after an API change;
- another generator that runs with TypeScript 6: all types would change their form for 42 MB on a developer's disk.

## Module `.github/`: open ideas

Explored 2026-12-31 (v0.12.88) from the workflows, the decisions in the backlog (batches 49, 53, 55, 75), and the real runs and settings on GitHub (only read, nothing changed). Not reviewed yet, and none has an
OpenSpec change. None changes the ranking.

What was found:

- The workflows are in good order: actions pinned to commits, read-only token, locked installs, CI in 2 to 4 minutes. `gh run list` shows no failed CI run at all. Of 170 runs, 4 failed, all of them the dependency audit.
- **Secret scanning and push protection are off** (GitHub's answer: "Secret scanning is disabled on this repository"). Our notes say they were turned on on 2026-11-16 (PUB-3); at that time they could not be read, only
  confirmed. Whether they were never on or went off later is unknown.
- **The weekly audit was red for 16 days.** 7 December: 8 findings, among them a critical one in `cross-spawn`. 15 December: 17. 21 December: 24, among them 15 for Django. Fixed on 23 December. The alarm worked; whether it reached
  somebody is not known.
- The other settings are as noted: private reports, Dependabot alerts, CodeQL (0 open), approval for outside contributors, the six required checks. Four medium alerts for `minimatch` are open.
- Work goes to `main` by direct push, so the checks run after the push, not before.

**P1: gaps in what the project does or promises today**

- **Turn secret scanning and push protection on.** Two switches in the repository settings, only for the owner. Then look at what the first scan of the history finds, and correct PUB-3. The app handles GitHub tokens and
  encryption keys, and the repository is public.
- **An alarm that stays until somebody acts.** When a weekly run fails (audit or GitHub API check), open one issue, or add to the open one, and close it after the next good run. It needs `issues: write` for one small
  separate job that installs nothing. Cheaper first step: check that GitHub's mails for failed runs arrive.

**P2: clear value**

- **Check the settings, not only the code.** The settings can change without a commit, as secret scanning shows. A small command for the owner that reads them with `gh` and compares them with a list in the repository: scanning, push
  protection, required checks, approval, token rights. By hand, because the token of a workflow cannot read all of them.
- **Security updates as pull requests.** Dependabot can propose only the updates that fix a known problem (`dependabot_security_updates` is off). Ordinary updates stay manual, as decided. It would have proposed Django and `cross-spawn` in early
  December. Try whether it handles `uv.lock` and three npm folders.
- **One pull request for all actions.** Dependabot opens one per action: five waited from 6 November to 23 December, two are open since 25 December. Group them, once a month, and give new versions some days
  before they are proposed (`cooldown`), which also protects against a hijacked release.
- **Check before `main`, also for the owner.** Push to a branch, and let auto-merge (off today) take it over when the six checks are green. Costs 2 to 4 minutes per release. The owner can still bypass in an emergency.

**P3: larger bets and small extras**

- **Test the newest Python too.** CI uses 3.12 only, but this computer runs 3.13. One more run of the backend tests, weekly instead of on every push.
- **Check the workflows themselves.** `actionlint` for mistakes and `zizmor` for security. CodeQL already looks at actions, so try once by hand what they add.
- **Let GitHub enforce the pinned actions.** The setting "require actions to be pinned to a full commit" is off. The files keep the rule today; the switch keeps it for the future.
- **Releases on GitHub.** At version 0.12.88 there is not one tag. A tag and a release with the text from the CHANGELOG, by hand or by a workflow after a push that changes `VERSION`. Useful once somebody else runs the app.
- **Templates for issues and pull requests.** Already in §5. A short form that asks for version, system and the `error_id`, and points to private reporting for security problems.
- **Keep the weekly runs alive.** GitHub stops scheduled workflows of a public repository after 60 days without activity, and that is when nobody looks. Only a note in the README for a long break.

Suggested order: secret scanning today (two switches), then the alarm, then the Dependabot changes as one small change.

Considered and left out:

- starting the production image, tests with Redis and a worker, screenshots, and naming tests that needed a second try: listed under `config` and `e2e`;
- a warning for breaking API changes: listed under `tools/api-types`;
- running only the jobs whose files changed: a required check that does not run blocks the merge, and CI takes only minutes;
- caching installed packages to save a minute: more ways to go wrong than time won;
- a minimum test coverage: a number that is easy to satisfy and says little;
- publishing by CI: nothing is hosted yet.

---

# Can ship now (no ranking change)

## Discovery and repository data

### 16. Data access and repository hygiene

Round 6 (2026-10-22), from the `performance-cleanup` review and `/simplify` pass.

- **Stored activity on `Repository`.** `latest_snapshot()` slices a prefetch, which Postgres
  runs as `ROW_NUMBER()` over every snapshot of the prefetched repositories. The `-id` index
  tie-break shipped (v0.12.11) and the remaining sort was accepted as bounded (Q-10, v0.12.13:
  0.4 ms; `DISTINCT ON` still sorts on PostgreSQL 18). Keeping the activity fields (or a
  pointer to the newest snapshot) on `Repository` would remove the read entirely. Since
  v0.12.65 every reader computes the label when it reads (`features.current_activity`, SQL form
  `repositories.queries.with_current_activity`; `Bug_Backlog.md` MAT-1, CR5-2): store the counts
  and the capture time, never a label, and keep the parity test. Up to ten snapshots per project are
  kept, and only the newest is ever read outside the admin: with the fields on `Repository` the table
  can go.

## Freshness and client

### 14. Client freshness and paging

Round 4 (2026-10-21), from the `frontend-correctness` review and cleanup pass.

- **A not-found page** (from batch 45, ROUTE-10, 2026-11-03). Unknown paths render the sign-in
  page (`*` → `LandingPage`), which never says "not found"; signed-in users are sent to the
  dashboard. A small not-found page (with the way to sign-in or the dashboard) belongs with the
  interface revamp (§18).
- **Own list actions without a second refetch** (from batch 44, APP-8, accepted). Save, unsave,
  dismiss and restore move the `recommendations` data version, so the acting tab refetches that
  area once more on the next route change. A "seen" path in `useDataVersions` after the user's
  own list mutation would skip it, but must not hide a background change that lands in the same
  window.
- **Clamp past-the-end pages on the server.** `/recommendations?page=N` past the end returns
  404, and the client has two recovery paths (404 → page 1, emptied page → previous page).
  Returning the last page (with its number) removes both; with the list refetched after a
  dismissal, the optimistic-page guard goes too.

### 18. Interface revamp

Round 9 (2026-10-27), requested by the owner. The interface grew page by page with phases
(one `max-w-3xl` column, shadcn/ui defaults); a revamp would give it one design. No ranking
change, so it can ship now, but it is big: one OpenSpec change per step, starting with the
design direction.

- **Screenshots.** README images (`docs/screenshots/`, v0.12.76) show the old interface: retake
  them when a revamp step changes those pages.
- **Design direction (owner review, 2026-11-15).** Agreed on a dashboard sample (`frontend-design`
  skill; Claude canvas "ContribFinder interface direction",
  `https://claude.ai/artifact/6afpDBSZBnAQQZtyoCSMom`, private to the owner). Decisions:
  - *The one bold element: the evidence thread.* Each card draws lines from the user's work
    ("From your work": repos, top language, interests) to the project's technologies ("In this
    project"). Selecting one of your repos highlights its lines and the technologies it reaches.
    Needs an API addition: reasons are text only today; the thread needs, per reason, which of the
    user's repos or interests support which project technology (data the backend already stores).
    Its own OpenSpec step. Below about 600 px the thread becomes a list ("Django: shop-api,
    ledger, contrib-bot").
  - *Card.* Two zones: evidence (match label, repo name 28 px, owner and activity, the top reason
    at 18 px capped at 60ch, the thread capped at 640 px, "Also: ..." one more reason) and an
    action rail (issues that fit you as a block, or a dashed "No open issues fit you yet"; Open on
    GitHub; Save and Hide pinned at the bottom). Match labels: Strong filled ink, Good outlined,
    Partial dashed (told apart without color). Technology chips: green outline = shared with
    you, dashed = not in your profile.
  - *Palette (light / dark).* Two hues carry meaning, the rest is neutral: green = your evidence
    (`#1F6B4F` / `#7CC4A1`, chip `#E2EFE8` / `#1C3329`), blue = links, actions, focus (`#2950C8` /
    `#9BB0F5`). Page `#F3F5F4` / `#11161C`, surface `#FFFFFF` / `#171E26`, rail `#F8FAF9` /
    `#1B232C`, sync strip `#EEF4F0` / `#15221D`, ink `#17202A` / `#E6EAE8`, secondary `#55606A` /
    `#9AA5AE` (6.1:1 / 6.8:1), lines `#DDE2DF` / `#29323C`, strong lines `#C3CBC7` / `#3A4550`.
    Errors in text only, brick `#A3341F` / `#F08C78`.
  - *Type.* Bricolage Grotesque (names, headings; 800 for the wordmark and page title) and
    Atkinson Hyperlegible Next (body). Both self-hosted (CSP). Scale 13 / 15 / 18 / 22 / 28 / 40.
  - *Shape and space.* 4 px step; radius by size: tags 4, controls 6, panels and cards 10. No
    shadows; a line or a tint separates.
  - *Header.* Light (white, bottom line), not dark: a dark top band with left links read as
    GitHub, and the app links to GitHub everywhere. Page links on the left after the logo (four
    items; the right side is for the account), current page marked by a 2 px ink underline.
    Pipeline status as a pale green strip under it, Refresh on the right.
  - *Wide screens.* One centered column, at most 1360 px; header and strip backgrounds full
    bleed, content aligned to the logo. Margins are page color on purpose (line length, eye
    travel). Gutters 32 px, 16 px on phones. Optional later: 1520 px at 2200 px and wider.
  - *Sidebar navigation: not now.* A nav sidebar plus the filter column takes about 520 px from
    the cards. Revisit at about six pages; then a combined sidebar (nav, the page's own panel
    such as filters, account and theme at the bottom), not two left columns.
  - *Dark mode.* Every token has a dark value. Planned: a System / Light / Dark switch in the
    header next to the username (System default), stored per browser, theme set on `<html>`
    before first paint; one mechanism (today `index.css` follows only `prefers-color-scheme`
    while declaring an unused `.dark` variant).
  - *Not designed yet:* phone width (thread list, filters in a sheet, links in a menu, the action
    rail as a bottom bar), detail, onboarding, profile and saved pages, and the pages added since
    (search, account, sample, issues).
  - *Next:* the first OpenSpec change: tokens, self-hosted fonts and the theme switch in
    `index.css`, no page changes.
- **Design direction first.** Tokens (color, type scale, spacing, radius) in one place, dark
  mode, an empty/loading/error pattern used by every page. Decide before touching pages. Since
  0.12.57 `src/components/Loaded` holds the data-first order (data, else error, else loading) for
  sections and cards; detail pages and lists with 404 or empty states still gate inline.
- **Dashboard layout.** `AppShell` stacks profile summary, learning goals, language chart,
  repository and contribution lists, pipeline status, filters and the list in one column; the
  last releases made it longer. A wider layout (profile and filters beside the list, the
  pipeline as a compact header bar) would show more recommendations above the fold.
- **Recommendation cards.** Match label, reasons, technologies, activity, setup facts and
  issue counts compete on each card. A clearer hierarchy: label and the top reason first, the
  rest on demand; consistent badges for technologies and difficulty.
- **Detail pages.** Recommendation and issue details as sections with a sticky summary (match
  label, GitHub link, save/dismiss) instead of one long scroll; the issue page keeps "from
  GitHub" and "ContribFinder analysis" visibly apart (spec `issue-matching`).
- **Onboarding.** The sync steps (`SyncSteps`) and discovery card as one progress view that
  explains what happens next and roughly how long it takes.
- **Profile.** Skills with their evidence (`SkillGroups`), interests and languages as one
  readable profile page instead of dashboard blocks.
- **Saved and hidden lists.** Same card as the dashboard, with the save/hide reason shown.
- **Mobile.** Every page usable at phone width (filters in a sheet, actions reachable).
- **Accessibility audit** (§5): keyboard paths, focus order, contrast in both themes, screen
  reader names; the axe check per page has a change (`check-every-page-in-browser`).
- **Constraints that stay:** match labels and evidence, never a percentage (CLAUDE.md §2);
  activity as observable signals, never "healthy"; setup facts shown as found / not found /
  not available, never "No"; everything under the built app's CSP (no inline scripts, no
  foreign origins: fonts and icons self-hosted, `csp.config.ts`); no new dependency without a
  reason (0.12.23 built the dismiss menu by hand for that); browser tests locate elements by
  role and name, so renamed buttons and headings need the e2e specs updated in the same change.
- *Tooling:* the `frontend-design` skill helps once the direction is set (design direction and
  a detector: the Impeccable note below; motion: the transitions.dev note, and
  why not GSAP skills or React Bits; app-screen references: the Taste Skill note); screenshots of the
  current pages are the baseline to compare against.
- *shadcn skill* (checked 2026-10-27). Authentic: documented at `ui.shadcn.com/docs/skills`, the
  skill is `skills/shadcn/SKILL.md` in the official `shadcn-ui/ui` repository, and the `skills`
  CLI (npm `skills`, `vercel-labs/skills`) is Vercel Labs'. Install only with the exact
  `npx skills add shadcn/ui`: copies elsewhere differ (`vercel-labs/vercel-plugin`, third-party
  registries; one copy rated "Critical" in a Tessl scan). Nothing malicious in the SKILL.md, but:
  - it runs `` !`npx shadcn@latest info --json` `` every time it loads (latest, unpinned npm
    package, network);
  - `allowed-tools: Bash(npx shadcn@latest *)` pre-approves every shadcn command, including
    `add --all -y` and `init ... --force` (overwrites `components.json` and CSS);
  - it can pull code from third-party registries (`@magicui`, `@tailark`, `@bundui`,
    `owner/repo`);
  - it references files not yet read (`rules/*.md`, `cli.md`, `design-system.md`,
    `scripts/showcase-coverage.mjs`).
  Against this repository's rules: `add` brings Radix dependencies (no dependency without a
  reason), presets and `apply --only theme,font` may add foreign web fonts that the built app's
  CSP blocks (self-host or extend `csp.config.ts` on purpose), and it does not know the product
  rules above. If used, at the start of the design-direction change: install project-level (not
  `-g`), read every installed file, narrow or remove `allowed-tools` so each command asks,
  consider dropping the load-time command, and add a CLAUDE.md rule (components only through a
  reviewed `add`; never `--all`, `-y` or `--force`).
- *transitions.dev skill* (checked 2026-10-30, not installed; from the repository page only,
  `SKILL.md` not read). `npx skills add Jakubantalik/transitions.dev`: a third-party library of
  UI transitions as plain CSS snippets (`:root` custom properties, `t-*` classes, a
  `prefers-reduced-motion` guard), 18 reference files (`01-card-resize.md` …
  `18-texts-reveal.md`) plus `transitions-ui-generation` (skeleton reveals, dependency-free
  runtime). No Framer Motion or View Transitions API. Candidate for a motion step after the
  design direction, and for loading states (dashboard cards, profile, onboarding progress).
  Against this repository's rules:
  - motion before tokens is backwards: its `:root` variables and `t-*` classes must fit the
    tokens the design direction defines (and shadcn's theme variables);
  - never `transitions-refine` (injects a `<script>` into the running app and starts a local
    relay: the built app's CSP blocks it, and it should) or the `transitions-dev` CLI's Pro
    recipes (browser sign-in);
  - the README is inconsistent (12 transitions listed, 18 files, "43+" claimed).
  If used: install only the `transitions-dev` skill folder, project-level, after reading every
  file; snippets copied in through a reviewed change, kept under the reduced-motion guard.
- *Impeccable* (checked 2026-10-30, not installed; from npm metadata and the repository README,
  skill files not read). `npx impeccable install`: npm `impeccable` 4.8.0 by Paul Bakaus
  (`github.com/pbakaus/impeccable`, `impeccable.style`; first published 2026-03-30). No npm
  install scripts; optional per-platform CLI binaries (`@impeccable/cli-windows-x64`, ...).
  Better fit than transitions.dev, for the design-direction step itself:
  - 24 commands: plan (`init`, `shape`, `document`, `extract`), steer (`typeset`, `colorize`,
    `layout`, `animate`, `quieter`, ...), review (`critique`, `audit`), finish (`polish`,
    `harden`, `adapt`, `optimize`, `onboard`). `PRODUCT.md` and `DESIGN.md` are committed:
    the written direction and tokens §18 asks for before touching pages.
  - A detector, 62 deterministic rules, no LLM or key: `npx impeccable detect <dir>` (JSON,
    GitHub Actions annotations, exit 2 on findings), usable as a CI check. On `.tsx` source
    only pattern rules run; contrast and tiny text need a rendered page.
  Against this repository's rules:
  - the installer adds a design hook that scans every UI file the agent edits, and installed
    hooks run even when the model's commands are denied (outside the permission prompts);
  - an engine binary downloads on first use to `~/.impeccable/bin/`: outside the repo and
    outside `npm run audit:deps`;
  - a new design fetches the impeccable.style catalog and sends an anonymous record of the
    directions shown and chosen (`npx impeccable telemetry off` / `DO_NOT_TRACK=1` stops the
    record, not the fetch);
  - it writes subagents and `.impeccable/` (`config.json`, `design.json`); the README does not
    list every file it puts under `.claude/`;
  - it flags Inter as overused and steers toward another font: any web font must be self-hosted
    or the built app's CSP blocks it (`csp.config.ts`).
  If used, at the start of the design-direction change: `--providers=claude --scope=project`,
  decline the hook, telemetry off, read every installed file before the first run, commit
  `DESIGN.md` as the source of the tokens. Smallest footprint: no skill, only a pinned
  `npx impeccable@4.8.0 detect apps/frontend/src` in CI.
- *Taste Skill* (checked 2026-10-30, not installed; read the marketplace manifest, file tree,
  `SKILL.md` and a scan of the scripts). `/plugin marketplace add Leonxlnx/taste-skill`: plugin
  2.1.5, MIT, one skill `design-taste-frontend`. It deals one of 20 researched directions,
  builds with credited photos from open collections, checks the page in a real browser at 1440,
  768 and 390 px and fixes the worst problems from screenshots (up to three rounds); v2.1 adds
  app screens (`inspect.mjs --app`). Footprint is small: the manifest declares only the skill
  folder (no hooks, commands, MCP servers, `allowed-tools` or telemetry seen); scripts need
  Node 22+ and a local Chrome/Edge/Chromium and install nothing; `inspect.mjs` serves files on
  `127.0.0.1` and drives the browser over CDP; only `assets.mjs` uses the network (Openverse,
  Wikimedia Commons, Art Institute of Chicago, the Met, archive.org, NASA; no keys); working
  files in `.taste-skill/`. Weakest fit of the three:
  - built for landing pages and award-style sites; this app has one landing page and is
    otherwise app screens;
  - 30-45 minutes and "a few hundred thousand tokens" per build (README);
  - its description triggers on almost any page work, so installed it would take over ordinary
    frontend edits;
  - its house style and directions would compete with the design direction §18 decides first;
  - photos must be downloaded into the repo (remote images are blocked by the CSP);
  - a plugin marketplace follows the author's repository, so later versions arrive unreviewed.
  Not to install. Worth reading as input to the design-direction change:
  `references/app-screens.md`, `layout.md`, `type.md`; `inspect.mjs --app` could check the
  redesigned pages at three widths if Playwright does not already.
- *GSAP skills* (checked 2026-10-30, not installed; read the file tree, plugin manifest,
  README and skill front matter). `greensock/gsap-skills`: official, MIT, about 17.5k stars;
  eight skills (core, timeline, ScrollTrigger, plugins, utils, React, frameworks, performance).
  Markdown only: the manifest points at `./skills/`; no scripts, hooks, MCP servers,
  `allowed-tools` or network. Install `/plugin marketplace add greensock/gsap-skills` or
  `npx skills add https://github.com/greensock/gsap-skills`; only the `greensock` repository
  (forks and mirrors exist). Against this repository's rules:
  - useful only with GSAP, and the frontend has no animation library: `gsap` plus `@gsap/react`
    would be a new dependency for a data-heavy app where CSS transitions suffice;
  - the README and skill descriptions tell agents to recommend GSAP for any animation request
    without a named library, so installed it pushes `npm install gsap` (which only the owner
    runs: `allow-remote=none`);
  - its strengths (ScrollTrigger, SplitText, MorphSVG) suit marketing pages, not the dashboard.
  Good parts if GSAP is ever chosen: `gsap.matchMedia()` for reduced motion, `useGSAP` cleanup
  on unmount. Not now; only if the motion step chooses GSAP on purpose (reason recorded), then
  with this official skill.
- *React Bits* (checked 2026-10-30, not installed; read repository metadata, licence, README
  and `public/r/registry.json`). `DavidHDev/react-bits`: about 50k stars; 215+ animated
  components and backgrounds, each in JS/TS and CSS/Tailwind flavors. Not a skill: the free
  agent route is the shadcn MCP server plus a third-party registry
  (`"@react-bits": "https://reactbits.dev/r/{name}.json"` in `components.json`,
  `npx shadcn@latest mcp init --client claude`); the agent skills ("Agent Kit", 20) are Pro,
  paid. Licence MIT + Commons Clause: use in an app is fine, selling or redistributing the
  components is not. Against this repository's rules:
  - dependencies: across 1,274 registry entries, `motion` 112, `@hugeicons/*` 112 (duplicates
    lucide), `gsap` 72, `ogl` 40, `three` 24, `matter-js` 8, `@react-three/*` a few; most
    components bring one;
  - the style is WebGL showpieces for landing pages (Ballpit, Liquid Chrome, Laser Flow); only
    a few fit app screens (count-up, text reveal, animated lists);
  - the MCP route is the third-party-registry pull the shadcn note warns against, and an added
    component brings its dependencies;
  - WebGL and canvas components may need CSP changes (not checked; test against the built
    app's policy, `csp.config.ts`);
  - the README is largely a Pro upsell.
  Not to install; no registry, no MCP. At most, in the motion step, one dependency-free CSS or
  Tailwind flavor copied by hand through a reviewed change, under the reduced-motion guard.

### 9. Profile freshness

- Beat schedule (`config/settings/base.py`) has no user resync: the profile is frozen until the
  user clicks Refresh, while recommendations keep refreshing against it. Option: weekly resync
  for users active in the last N days, within the GitHub budget.

## Platform and tooling

### 15. Dev tooling and operations

Round 5 (2026-10-21), from the `dev-scripts-checks` review and cleanup pass.

- **Error handling for views the browser navigates to** (same review). The OAuth callback catches
  `Exception` itself to redirect instead of a JSON 500; a small redirect-on-error wrapper for
  navigation views would replace that one-off catch-all.
- **A 401 rule per query, not per key** (from the batches 32–34 `/simplify`, 2026-11-02). The
  query cache special-cases the identity query by hash (`isMe`) and, since 0.12.47, by whether it
  held data; mutations use `meta.endsSession`. A query `meta` opt-out (set by `useMe` while it has
  no identity) would make both sides one mechanism.
- **The backlog owns sending its refreshes** (same pass, SIM-11). `queue_batch` stamps
  `refresh_queued_at`, and the task unstamps refused sends and renews on retry
  (`backlog.mark_queued`/`unmark_queued`); a `backlog.dispatch(batch, send)` would keep every
  stamp rule in `backlog`. `services/dispatch` (0.12.79) cannot unmark, so the backlog keeps
  `send_refreshes`.
- **Stop job recovery at the first broker refusal** (`Bug_Backlog.md` SIM6-9). During an outage
  `_requeue` waits the broker timeout once per remaining job; the `sync-jobs` spec says recovery
  continues past a refusal, so this needs a spec change.
- **Own error code for a refused revocation** (SIM6-14). `decide_retry` maps `OAuthError` to
  `internal_error`, so `revoke_later` passes `expected=(OAuthError,)`; a dedicated code removes
  that but changes the revocation audit's `error_code`.
- **Retire `DELETE /recommendations/{id}/save`** (same pass). The SPA unsaves through
  `DELETE /saved/{repository_id}` since 0.12.53; the old endpoint still 404s once a generation
  drops the recommendation. Deprecating it in OpenAPI first, then removing it, is a contract
  change and needs its own OpenSpec change.
- **Phrase matching without a case-folded lookup** (same pass). `PhraseMatcher` matches with
  `re.IGNORECASE` and maps the match back through `casefold()`, skipping the few variants that
  fold differently (dotless `ı`). Named groups per slug (`match.lastgroup`) would map every match
  directly. No ranking change for ASCII text, but it touches every taxonomy path.

### 5. Platform

- **GitHub API budget across users.** Search allows 30 requests/min per token and the
  app-credential backlog is shared. Model what many concurrent onboardings do.
- **Accessibility.** The automatic check of every page has a change (`check-every-page-in-browser`, module `e2e`). Left is what no program finds: keyboard paths, focus order,
  screen readers (§18).
- **Observability.** Stage latencies, failure-rate trends (post-MVP: Sentry/Prometheus).
- **Public repository, what is left** (public since 2026-11-16; history in `Bug_Backlog.md`
  batches 55 and 75). Optional: `CODE_OF_CONDUCT.md`, issue and pull request templates (GitHub's
  community profile was at 71%), and CodeQL among the ruleset's required checks once it stays quiet.

## Evaluation

### 3. Evaluation rigor

See also the module `evaluation` (2026-12-31), which measured what the benchmark can tell.

- **Significance gate.** Whether the improvement rule should also require a marked NDCG@10
  bootstrap interval (the intervals are printed since v0.12.19; v2's NDCG@10 +0.0195 is
  [-0.0023, +0.0501]). Decide once real developers make the benchmark larger (K-1, optional); with
  six developers a gate would refuse almost every change.
- **Inter-rater agreement.** Single judge today. A second judge on about 10 rows (Cohen's κ)
  shows whether the grades mean anything.
- **Pooling bias.** Only candidates discovery found get judged; unjudged = irrelevant, so a
  config that surfaces new good repos is penalized. For invented developers `longer-benchmark-pools` ends it (every
  candidate judged); it stays for real ones.
- **Discovery recall.** Evaluation starts from a fixed pool, so discovery misses are invisible.
  Add a stage metric: of the judged-relevant repos, how many did discovery find?
- **Issue-level evaluation** (K-3, already tracked). Since v0.12.87 `issue_sheet` compares two choices of
  issues on a blind sheet; the benchmark still judges projects only.

---

# Ranking-visible (must win on the benchmark)

## Ranking and matching

### 1. Matching techniques

- **Specificity weighting (IDF)** (tried on `benchmark-v1`: no clear effect, see module `matching`). `skill_match` (`services/matching/signals.py`) is coverage ×
  confidence, so a match on Python, pytest or TypeScript counts the same as a match on a rare
  framework. Weight technologies by inverse frequency over the catalog or candidate pool. It
  stays deterministic and configurable (`ScoringConfig.params`).
- **Time decay on skill evidence.** The decay in `services/profiling/confidence.py` is per
  repeat, not per time. Since v0.12.85 the profile says when an old skill was last seen
  (`SkillEvidence.observed_at`), but the date never lowers the confidence: a skill last seen years
  ago weighs the same as last month's.
- **Diversity in the top-k.** Nothing stops ten Django plugins or five repos from one owner
  filling the top 10. Add a per-owner cap or MMR-style re-ranking as a separate stage after
  ranking (invariant §3.4).
- **Use stated preferences / user intent.** `preferred_project_size` and
  `preferred_issue_difficulty` are never read by any service. "I want to learn Rust" shipped in
  v0.12.85 (learning goals). Left: skills the user says they already use ("You told us", never mixed
  with observed ones), which is the cold-start answer for users with few public repos, and suggesting
  a goal from README lines such as "currently learning Rust", which count as knowing Rust today. Moved here
  from the module `recommendations` (2026-12-30):
  - a keyword that every discovery also searches for ("Found through your keyword"). It names a topic the
    catalog lacks, which a goal cannot; the spec must then allow it next to "a search leaves the
    recommendations alone". Nobody has searched yet, so wait for use;
  - "Never show me ...": rules the user sees and can remove (no large projects, none mainly in PHP), offered
    after "Too big" or "Not my stack". No learning from behaviour.

### 2. Contribution-success signals

Openness is currently CONTRIBUTING plus labels plus templates. Signals that better predict a
merged first contribution:

| Signal | Status | Source |
|---|---|---|
| Maintainer responsiveness (median time to first reply on issues/PRs) | missing | issue/PR timeline |
| Outside-contributor merge rate | partly: count of occasional contributors merged in 90 days shown since v0.12.86, no rate, never scored | PR search excluding members |
| Issue already being worked on (linked open PR) | partly: noted since v0.12.86, offers in comments since v0.12.87; neither changes the choice (module `repositories`) | assignee is filtered in `services/matching/issues.py`; linked PRs are not |
| Issue heat (many comments, unassigned = contested or blocked) | missing | `comments` already on the payload |
| Last maintainer activity on the issue | missing | issue timeline |

Show them as observable facts ("Maintainers usually reply within 3 days"), never "friendly"
(invariant §3.7). Measure the GitHub API cost per repo against the discovery budget first. The
count of newcomers and the linked pull requests are stored already
(module `repositories`, v0.12.86).

## Retrieval

Ranking only reorders what discovery finds. All four search strategies (`services/discovery/queries.py`)
are keyword search (since v0.12.86 a run also adds up to 10 stored projects, `stored_match`); qualifiers are only `archived/fork/pushed/stars/-user`. Retrieval changes
need the discovery-recall metric (§3) first, or gains stay invisible. (Round 2, 2026-10-20.)

### 11. Code-or-list detection

Round 3 (2026-10-21), from the `discovery-repository-data` change (v0.12.7) and its first real
discovery run; also §12 and §13.

- **`not_code` by content, not only markers†.** Today a suspected list (`awesome-*`, list
  topic) is code when it declares manifest dependencies, and docs repositories without a list
  marker always pass (K-4; seen again 2026-12-29 on the real profile: an internship list and a
  course repository among 40 recommendations). Lists often carry lint or site tooling
  (`awesome-lint`, mkdocs), so dependencies are weak evidence. Stored data already allows a better signal: share of
  non-markup bytes in `RepositoryLanguage`, README link density, or source files at the root
  (the root listing is already fetched for manifests, and the setup facts read from it are
  stored since v0.12.24). Needs a judged sample of lists and
  tools first, since it decides what users can be shown at all.

### 12. Search budget

- **Act on the yield report†.** `discovery_report` (v0.12.25) shows, per strategy and star band,
  how many results each request returns and which rejections eat them (`no_license` first in the
  first real run). Once enough runs exist: narrow the query type that wastes most of its page,
  move budget between strategies or bands, or give a high-yield query a second page. Each of these
  changes what users are recommended, so it must win on the benchmark and show its gain in the
  report.
  Since v0.12.64 shares split by largest remainder and the report counts runs without a search
  apart (`Bug_Backlog.md` DSC-4, DSC-5), so a share change behaves as configured.

### 6. Retrieval sources

- **Opportunity qualifiers** (measured in module `discovery`). GitHub search supports `good-first-issues:>0` and
  `help-wanted-issues:>0`; unused. One query variant per strategy, or a band-style mix.
- **Upstream dependencies ("contribute to what you use").** Manifests are already parsed; map
  each package to its repo via registry metadata (PyPI `project_urls`, npm `repository`, crates
  `repository`, Go module path). Strongest contribution prior; explanation is honest ("You
  depend on X in 3 repos"). Needs non-GitHub HTTP: a separate module (e.g.
  `services/registries/`) with the same retry, cache and degrade-on-failure rules.
- **`similar_repo`.** In the FR-REPO-002 source enum, never built. Seed from saved and
  contributed repos (topics, dependencies, owner). Feedback changes what is found, not the score.
- **Starred repos.** `GET /users/{u}/starred`, public, no scope. Candidates plus a strong
  interest signal. Disclose on the privacy page.

## Learning from interaction

### 4. Learning from interaction

Follow-ups of the shipped feedback ideas (see "Shipped"); each needs real traffic or real-developer grades (K-1, optional).

- **Intervals on the report shares.** `feedback_report` shares have no uncertainty yet; add
  them once there is enough traffic for them to mean something.
- **What happened after a view.** Views are stored and only counted. "Of the projects opened here, how many were then saved,
  opened on GitHub, hidden or left alone", per label and configuration, shows projects that looked right on the card and
  lost the user on the page. Needs no new data, only traffic (from the module `feedback`, 2026-12-30).
- **Dismiss reasons against grades.** Compare the reasons users give with K-1 grades of 0: do
  "not my stack" dismissals match what a judge grades irrelevant?
- **Move the label bands†.** If real use shows the labels out of order (calibration verdict),
  change `params.bands`; a ranking change, so it goes through `evaluate_ranking`. Seen 2026-12-30 on the one
  real list: all of the first 20 projects are "Strong", 25 of 40 in total, and the minimum score has never
  left anything out (lowest 0.33, minimum 0.10). On the benchmark the label holds (18 of 22 "Strong" are
  graded 2), so judge a real list before moving anything.

---

# Shipped

Newest first.

| Idea | § | Shipped in |
|---|---|---|
| Say which setting is wrong; notice a misspelled one | `config` | v0.12.89 |
| GitHub scopes and privacy periods that match what users are told | `config` | v0.12.89 |
| Database limit, example values, health probes, encrypted Redis | `config` | v0.12.89 (a real encrypted Redis not tried) |
| Production image with the admin's styles, checked in CI | `config` | v0.12.89 (CI job not run yet) |
| A blind issue sheet that can say "cannot be told" | `evaluation` | v0.12.89 (K-9 not judged yet) |
| Judge a sheet in the terminal (`judge_sheet`) | `evaluation` | v0.12.89 |
| Blind sheet for projects (`project_sheet`) | `evaluation` | v0.12.89 (K-8 not judged yet) |
| Real developers kept out of the public repository | `evaluation` | v0.12.89 |
| Longer pools and learning goals in the benchmark (`personas-v2`) | `evaluation`, `matching` | v0.12.89 (v1 ahead of v2, inconclusive; baseline not written) |
| Simple orders and signals that change nothing in the report | `evaluation` | v0.12.89 (information only) |
| Use each holdout once, and prove it | `evaluation` | v0.12.89 |
| Every page in the browser: errors, width, accessibility | `e2e` | v0.12.89 (found A11Y-5 and LAY-1 to LAY-3) |
| Browser tests for leaving, and from sign-in to results | `e2e` | v0.12.89 |
| Seed the bad days and awkward projects | `e2e` | v0.12.89 |
| Three different reasons on a card, with the matching issues | `recommendations` | v0.12.88 (display only) |
| Saved projects keep their match, and the page says why one is not recommended | `recommendations` | v0.12.88 (a generation with 200 saved projects takes 1.4 s) |
| Save, hide and see the issues of a search result | `recommendations` | v0.12.88 (latest search only; never enters the pool) |
| Try a configuration on a real list (`preview_config`) | `recommendations` | v0.12.88 (no verdict; not run on a real list yet) |
| Nothing saved is lost by a slip | `feedback` | v0.12.88 (Undo and Restore save again; "Remove" asks first) |
| Do not count "Already know it" as a bad match | `feedback` | v0.12.88 (report only) |
| Ask for the reason after hiding; hidden entries one can recognize | `feedback` | v0.12.88 |
| Record the other ways to GitHub; keep what an event was about | `feedback` | v0.12.88 (internal, named on the privacy page) |
| Matching issues of saved projects | `feedback` | v0.12.88 |
| Check the request limits at startup; refuse an old database | `core` | v0.12.88 (worker and beat now stop on invalid settings too) |
| Health by the database only; notice every periodic task that stopped | `core` | v0.12.88 (200 and `degraded` without Redis) |
| Do not let browsers keep personal answers | `core` | v0.12.88 |
| A number for an unexpected error; mask passwords in addresses | `core` | v0.12.88 |
| Match the issue, not its form; let issues for newcomers through† | `issues` | v0.12.87 (not judged yet, K-9) |
| Do not call an issue "beginner" because it is short† | `issues` | v0.12.87 (not judged yet, K-9) |
| Leave out issues that are not ready to start† | `issues` | v0.12.87 (not judged yet, K-9) |
| More words for "help wanted"† | `issues` | v0.12.87 (with the first one) |
| Tell what kind of work it is; show that a maintainer opened it | `issues` | v0.12.87 (shown, never scored) |
| One list of all issues that fit | `issues` | v0.12.87 (page "Issues") |
| Say when somebody offered to do it | `issues` | v0.12.87 (a note only, from one page of comments per project) |
| Find issue templates where projects keep them† | `repositories` | v0.12.86 (an organization's shared templates stay unseen) |
| Link the contributing guide | `repositories` | v0.12.86 |
| Say which issues somebody is already working on | `repositories` | v0.12.86 (a note only; another issue instead stays open) |
| Show whether newcomers get in | `repositories` | v0.12.86 (as "occasional contributors"; shown, never scored) |
| Keep saved projects fresh; dismissed projects give up their place† | `repositories` | v0.12.86 |
| Say when most issues are not in English | `repositories` | v0.12.86 (other scripts only) |
| "Would this project suit me?" | `repositories` | v0.12.86 (in the GitHub search) |
| Look below the top edge of each star band† | `repositories` | v0.12.86 (not judged yet, K-8) |
| Use the projects we already analyzed† | `repositories` | v0.12.86 (10 per run; not judged yet, K-8) |
| Learning goals | `developers` | v0.12.85 (up to three; stated skills stay open, §1; strength 0.40 not yet judged on a real discovery) |
| Hide a skill or interest; leave out contributed projects | `developers` | v0.12.85 (undo for both) |
| Interests that say something† | `developers` | v0.12.85 ("Open source" never matched; contribution weight 0.30; NDCG@10 0.9654 to 0.9661) |
| Own languages and frameworks as filters, link from a skill | `developers` | v0.12.85 (interface only) |
| Summary from well-evidenced skills, "last seen", experience level on the privacy page | `developers` | v0.12.85 (unused fields deleted) |
| HTTPX, aiohttp and Model Context Protocol in the catalog† | `developers` | v0.12.85 (the benchmark has no project with them; released by the owner's decision) |
| Topics of contributed projects as topics† | `github` | v0.12.85 (weight 0.30, compared on one real profile) |
| Languages a pull request touched† | `github` | v0.12.85 (kinds of file only; 9 pull requests read once in a real sync, no confidence of that profile moved) |
| Why a job waits and until when; "Waiting to start"; one list of failure hooks | `jobs` | v0.12.84 (checked with a stopped worker) |
| User jobs before repository refreshes | `jobs` | v0.12.84 (priority; order checked on a real Redis) |
| Progress inside a step | `jobs` | v0.12.84 (counts only) |
| New projects marked after a refresh | `jobs` | v0.12.84 (a project that comes back is new again) |
| State of a refresh in the tab title | `jobs` | v0.12.84 |
| Scheduler and worker in the health answer | `jobs` | v0.12.84 (information only) |
| Say where the user has already contributed | `github` | v0.12.84 (yes or no, no count) |
| Merged contributions in `feedback_report` | `github` | v0.12.84 (a minimum; says little with one user) |
| One quick repeat of a failed request, response size limit, events fail on their own | `github` | v0.12.83 |
| Profile built from what arrived, and the page says what is missing | `github` | v0.12.83 (counts only, never raw metadata) |
| Contributions stay after GitHub stops listing them | `github` | v0.12.83 (tests only, no real account with pushes compared) |
| Dependency files below the root | `github` | v0.12.83 (own repositories only; a copied package counts too, known limit) |
| Choose which repositories count for the profile | `github` | v0.12.83 (own repositories only) |
| GitHub usage per job (`github_usage_report`) | `github` | v0.12.83 (background refresh not included) |
| Unchanged dependency files and recently read contributions not asked for again | `github` | v0.12.83 (languages: measured, not worth it) |
| API version `2026-03-10` and a weekly check against the real GitHub (`check_github_api`) | `github` | v0.12.83 |
| Unused profile fields no longer stored | `github` | v0.12.83 (OpenAPI 2.0.0) |
| Account page | `accounts` | v0.12.83 (restyled later with §18) |
| Sessions renewed by use, at most 90 days | `accounts` | v0.12.83 |
| Fewer repository refreshes for idle users | `accounts` | v0.12.83 |
| Public sample page | `accounts` | v0.12.83 (benchmark persona, static data) |
| Search inside matches (`q` filter and search box) | §19 | v0.12.82 (stored recommendations only) |
| Search GitHub by keyword, rank by profile | §19 | v0.12.82 (no-overlap results hidden and counted; found repositories never join the pool) |
| Expiring GitHub tokens (refresh token, renewal claimed on the row, renew before revoking) | `accounts` | v0.12.82 (only partly checked with a real expiring app; `Bug_Backlog.md` K-6) |
| Safe staff changes to users; deactivate and reactivate actions | `accounts` | v0.12.82 |
| Audit retention (90 days for both periods, settings) | `accounts` | v0.12.82 |
| Encryption key rotation (`rotate_token_encryption`) | `accounts` | v0.12.82 |
| No freshness run for deactivated or idle users | `accounts` | v0.12.82 (repository refreshes stay open) |
| Sign in again where it fails, return path, PKCE, sign out other devices | `accounts` | v0.12.82 |
| Feedback services take ids (`record`/`save` a recommendation id, `dismiss` a repository id) | §15 | v0.12.80 (views pass ids from the ownership check) |
| Difficulty signal names in the API schema (`DifficultySignal` enum; `SIGNAL_TEXT` checked by `tsc`) | §15 | v0.12.80 (schema only, body unchanged; `Bug_Backlog.md` SIM2-11, CR-9) |
| One "dispatch after commit" helper (broker refusal logged, never fails committed work) | §15 | v0.12.79 (`services/dispatch`; the backlog keeps `send_refreshes`, SIM-11) |
| One traceback rule for job failures (`internal_error` at ERROR with traceback, else WARNING) | §15 | v0.12.79 (`services/errors.log_failure`; `Bug_Backlog.md` SIM-10) |
| Generic migration round trip (every app to zero and back, schema compared, seeds checked) | §15 | v0.12.78 (`tests/test_migration_round_trip.py`, ~18 s) |
| Bulk repository locks behind one helper (rows and name holders in GitHub ID order before a batch of upserts) | §15 | v0.12.63 (`storage.lock_for_upsert`; `Bug_Backlog.md` FD-2, CR4-8) |
| Broker-refusal handling in one place (send each refresh, unmark the refused) | §15 | v0.12.63 (`backlog.send_refreshes`; the wider "dispatch after commit" helper stays open) |
| Browser tests on the production build (`vite build` + `vite preview`, CSP violations fail a test) | §14 | v0.12.38 (`E2E_DEV_SERVER=1` keeps the dev server locally) |
| Route-level id validation (`RouteId` wrapper for detail routes) | §14 | v0.12.37 (same dead ends; the page remounts per id) |
| Released-name refresh queued at commit (`backlog.queue_released`) | §13 | v0.12.36 (pooled holders only, not inline) |
| Labeled-issue fetch (entry-labeled issues beyond the recent cap) | §7 | v0.12.35 (only for capped repositories; default label names only) |
| Repository made public (licence, security policy, `main` ruleset, secret scanning, CodeQL) | §5 | 2026-11-16, after v0.12.76 (first CodeQL alerts fixed in v0.12.77; optional rest in §5) |
| CI hardening for the public repository (locked installs, SHA-pinned actions, no stored token, Windows runner tests) | §5 | v0.12.60 (backlog batch 49; Dependabot for actions only) |
| Dependency audit in CI (`pip-audit`, `npm audit`, accepted list, weekly run) | §5 | v0.12.34 (no CodeQL; Dependabot for actions since v0.12.60, npm and pip stay manual) |
| One JSON writer for management commands (`core/reports.py`) | §15 | v0.12.33 (T-14; non-ASCII kept in every file) |
| Content-Security-Policy (backend header; meta tag in the built SPA) | §5 | v0.12.30 (no reporting endpoint; the SPA host adds `frame-ancestors`) |
| New seeds stored inactive (`_seeding.store_inactive`, guard test) | §15 | v0.12.28 (v1/v2 seeds unchanged) |
| Data versions (refetch only the areas that changed, whatever changed them) | §14 | v0.12.27 (Y-6; S-8 narrowed; no timer) |
| Post-analysis pool cleanup (lists found by the run's own analysis leave the pool) | §11 | v0.12.26 (X-9) |
| Search yield per strategy and star band (`discovery_report`) | §12 | v0.12.25 (measurement only; acting on it is ranking-visible) |
| Setup readiness (CI, tests, dev container, Docker Compose at the root) | §8 | v0.12.24 (shown, never scored; root only) |
| Dismiss reasons (optional, reported per config) | §4 | v0.12.23 (never scored) |
| Match-label calibration in the feedback report | §4 | v0.12.21 (raw shares per label; bands unchanged) |
| Online feedback report per config (`feedback_report`) | §4 | v0.12.20 (shares of decisive actions; no impressions); undo across versions v0.12.69, also with `--config` v0.12.75 |
| Bootstrap intervals in the evaluation report | §3 | v0.12.19 (information only; no gate) |
| Activation off the request path (admin points to the command) | §17 | v0.12.18 (S-6; no tracked job) |
| Job status keys outside `['profile']` | §17 | v0.12.15 (S-9) |
| One registry of lazy components | §17 | v0.12.15 (S-10; still preloaded in every test file) |
| Keyset index for saved and hidden lists | §17 | v0.12.15 (S-11; plain index, no row-value comparison) |
| Helper modules fail loudly when run (`refuseRun`) | §15 | v0.12.13 |
| Activation as an explicit operator action (`activate_scoring_config`) | §15 | v0.12.13 (later seeds stored inactive in v0.12.28) |
| Keyset (cursor) pagination for saved and hidden lists | §14 | v0.12.12 (Y-7) |
| Profile refreshed when a generation finishes (part of "data versions") | §14 | v0.12.12 (Y-6 in part) |
| Lint and format `scripts/` in CI | §15 | v0.12.11 (P-5) |
| Line endings fixed in the repository (`.gitattributes` `* text=auto eol=lf`) | §16 | v0.12.11 (P-2) |
| One metadata write path (`_update_metadata` wrappers removed) | §16 | v0.12.11 (Q-12) |
| Tests import builders from `e2e.builders` | §16 | v0.12.11 (Q-12) |
| Snapshot index with the `-id` tie-break | §16 | v0.12.11 (Q-10 in part; the rest accepted in v0.12.13) |
| One `taskkill` per stop | §15 | v0.12.10 (Z-9) |
| Playwright browser tests for the main flows | §10 | v0.12.8 (backlog batch 9) |

## Module `accounts` ✅ (v0.12.82)

Explored 2026-12-25 from the code (backend app, `services/accounts.py`, `services/audit.py`,
`services/github/accounts.py`, `features/auth`), its specs and the backlog. Reviewed 2026-12-26
against the code and GitHub's current documentation. None of its ideas changes the ranking. The
shipped ones are the `accounts` rows above; the last four shipped in v0.12.83.

Considered and left out:

- undo after deletion (the spec promises deletion is complete at once), email and password sign-in
  (the profile comes from GitHub), and closing the two sign-in races accepted in the backlog
  (ACC-4, GH-6);
- removed in the 2026-12-26 review:
  - moving to a GitHub App: OAuth apps now have expiring tokens too, which leaves only the
    webhook for a revoked access, and that does not justify every user signing in again;
  - an account picker at sign-in: GitHub already shows it to people with several accounts signed
    in, and forcing it adds a step for everyone else;
  - "Rebuild my profile": Refresh already rebuilds the profile and keeps saved and hidden projects;
  - a fresh sign-in before account deletion: GitHub may approve it without asking anything, so it
    proves little, and the dialog already confirms;
  - revoking dormant accounts' tokens: GitHub revokes a token unused for a year itself; the
    background work is the part worth stopping (P2);
  - a data download: nearly all of it is public GitHub data or visible in the app. Reconsider if
    the app is hosted for other people, where a right to a copy may apply;
  - recent account activity, a deletion receipt and a notice when the privacy page changes: nobody
    asked, and each adds an endpoint, a stored version or a screen to maintain.

## Module `recommendations` ✅ (v0.12.88)

Explored 2026-12-29 and reviewed 2026-12-30 from the code, the specs, the local database (one profile, 40
recommendations; no feedback event, saved project or keyword search yet) and trial weights on `benchmark-v1` in memory.
One developer's list, so the numbers are an indication. Of 11 ideas 4 were left; they were built as four changes (the
`recommendations` rows above), none of which changes the ranking. What was measured is in the designs of those
changes.

Considered and left out:

- removed in the review of 2026-12-30:
  - "Start here" (one project with one issue on top): since v0.12.87 the page "Issues" lists all matching issues, best first,
    with the notes on pull requests and offers. "A difficulty that fits" is also hard to promise: 67 of 100
    recommended issues have an unknown one. Leaving out issues with a pull request stays open in the module `repositories`;
  - a choice of order: "Closest to your interests" has only 4 different values in 40 projects, so the usual
    order would decide most places. "Easiest to start" would be a second ranking that nobody has judged, and 25 projects have
    no difficulty to sort by. The filters and the page "Issues" serve the same wish;
  - a line on what does not fit: 13 of the 14 cases were "no matching issues", which the new card shows anyway (§18), as it
    does technologies that are not in the profile. Only one project was mainly in a language the user does not know;
  - more weight for frameworks: tried again with six weights (framework 0.12 to 0.25, language down to 0). The gain of at
    most 0.0029 in NDCG@10 comes almost only from one of six developers, is the same with 0.12 as with 0.25, and no interval
    excludes 0. Rare technologies are the better question (§1, IDF);
  - labels that tell projects apart: not an idea of its own, its numbers are now in "Move the label bands" (§4);
  - following a keyword, and "Never show me ...": both are stated preferences and moved there (§1);
  - comparing two configurations by mixing their lists: needs several active users, and there is no feedback event
    at all. Reconsider if the app is hosted;
- a project page by repository instead of by recommendation: large, and with the ideas above only old links to a project that left
  the list would gain from it;
- counting each technology once: main languages and frameworks count in two signals, which looks like a mistake, but the
  benchmark prefers it. NDCG@10 falls from 0.9661 to 0.9646 without the language signal, to 0.9593 without the framework
  signal and to 0.9312 without both, their weight moved to the skills;
- a cap per owner: the 40 projects have 40 different owners (stays in §1 for larger pools);
- a history of past lists, or what changed since the last one: new projects are marked, and the real cause for a
  saved project (P1) is the part that matters;
- showing the score or a share of fit: decided against (match labels only);
- a language model that writes the reasons: future scope (Phase 6), and reasons come only from computed signals.

## Module `feedback` 🟡 (v0.12.88)

Explored 2026-12-29 and reviewed 2026-12-30 from the code (backend app, `services/feedback.py`,
`services/evaluation/feedback_report.py`, `features/feedback`), the spec `recommendation-feedback`, the backlog and the
local database (one user, 40 recommendations, still no feedback event, save or dismissal). What users would do is therefore
not measured; the numbers below describe the 40 recommendations. Of 14 ideas 8 were left, one moved to §4;
seven were built in v0.12.88 (the `feedback` rows above). The last one, "Hide an issue", is still open (module `feedback`).

Considered and left out:

- removed in the review of 2026-12-30:
  - a next step for each reason ("Hide this skill" after "Not my stack", the size filter after "Too big"): a project is recommended
    for technologies the user has, so "Not my stack" is mostly about the others, and hiding a skill would change the whole
    profile because of one project. 33 of the 40 projects match three technologies or more, up to 15, too many for a
    notice of ten seconds. A visible rule after a reason stays in the stated preferences (§1, "Never show me ...");
  - going through the list one by one (Keep, Hide, Skip): the cards already have Save and Dismiss in one click, and 40 projects
    are two pages. A second page for the same decisions;
  - "Did you work on this?": belongs to contribution tracking (roadmap, post-MVP). Only one of the 40 projects has a
    contribution of the user;
  - turning feedback into grades: users react only to what was ranked high, so these grades would favor the
    configuration that made the list. Comparing the reasons with real grades stays (§4);
  - activity in the hidden list, for projects hidden as "Inactive": needs GitHub requests for projects the user refused. With the
    link from "Hidden entries one can recognize" the user can look;
  - which list pages were opened: needs several users to say anything, and the report already adjusts for the position;
  - using the stored views: a good question, but it needs traffic and no new data, so it can wait without loss. Moved to §4;
- learning weights from clicks: on the roadmap as post-MVP, against "feedback never changes the ranking" today, and there
  is no data. "Keep what an event was about" only keeps the way open;
- thumbs up and down next to Save and Dismiss: two more buttons that say the same;
- recording each card that scrolls into view: a lot of events about a person for little;
- notes and folders for saved projects: nobody has saved one yet;
- "others also saved": needs many users, and shows one user's interest to another;
- a retention period for events: they are the user's own, deleted with their data, and the report needs old ones. Reconsider if
  the app is hosted;
- rules such as "no large projects": part of the stated preferences (§1);
- already listed elsewhere: intervals on the shares (§4), the old unsave endpoint (§15), own list actions without a second refetch
  (§14), similar projects from saves (§6).

## Module `core` 🟡 (v0.12.88)

Explored 2026-12-29 and reviewed 2026-12-30 from the code (`core/`, `config/`), the spec `api-platform`, the backlog, and by
trying things out on the local installation (log masking, errors of the database and Redis drivers, wrong limits, response
headers, pending migrations). Of 13 ideas 7 were left, one of them split in two; all but one were built in v0.12.88
(the `core` rows above). "No password at the admin" is still open (module `core`).

Considered and left out:

- removed in the review of 2026-12-30:
  - moving each settings check to the app that owns the setting: `core/checks.py` is long, but works, and nothing gets easier for a
    user or operator. The useful part, the test, is in the first idea;
  - pending migrations in the health answer: a server that refuses to start on them never gets to say so;
  - logging slow requests: the web server's access log gives path and time, and PostgreSQL logs slow queries, both by
    configuration. When switching the access log on, leave out the query string: the sign-in callback carries a code there, and that log does not
    pass our filter;
  - a "doctor" command: `npm start` migrates and starts Redis, `manage.py check` covers the settings, the job admin
    lists failed jobs, and the periodic tasks are covered above;
  - logs as JSON: a few lines once something collects them;
  - explaining "too many requests": even with a sync, a discovery, a generation and a search running at once a visible page asks about
    100 times a minute, and 300 are allowed;
- 503 instead of 500 when the database is down: the app treats both the same and tries again;
- masking in the request log of the development server: tried, its lines already pass the filter;
- moving `config/exceptions.py` to `core`: tidier, but touches many imports for no effect;
- several health addresses (alive, ready): the health idea solves it with one. Reconsider with Kubernetes, which is ruled out;
- a `Permissions-Policy` header: the pages load no foreign code that could ask for camera or location;
- feature switches: settings and versioned scoring configurations cover today's needs;
- Sentry, Prometheus and Grafana: post-MVP on the roadmap;
- already listed elsewhere: GitHub budget across users, accessibility (§5), errors for pages the browser navigates to (§15).

## Module `issues` 🟡 (v0.12.87)

Explored and reviewed 2026-12-29 from the code, the specs, the local database (one profile, 40 projects
in the pool, 738 issues that can be recommended, 100 recommended ones), GitHub's answers for the 27
projects with recommended issues, and the comments of 22 of those issues. One developer's pool, so the
numbers are an indication. Of 12 ideas 8 were left; they were built as six changes (the `issues` rows
above), three of which still wait for the owner's judging. The benchmark does not judge issues (K-3, §3), so
they are compared on a blind sheet. What was measured is in the designs of those changes.

Considered and left out:

- removed in the review of 2026-12-29:
  - "No reply since ...": 9 of the 20 old issues without a comment were opened by the project itself, where it
    would mislead, and the issue page already shows the date and the number of comments;
  - GitHub's own type (Bug, Feature) for the kind of work: 6 of 27 projects use it, and for the recommended issues
    it only repeated our own type. Only "Epic" adds something (above);
  - the files an issue names: of 154 issues without a technology that name one, 106 only confirm the
    project's main language, which the P1 idea uses anyway;
  - saving and following an issue: this is the "contribution tracking" of the roadmap and should be planned
    there; nobody has saved a project in the local database yet;
  - contributing guide and setup facts on the issue page, and "5 of 14 matching issues": merged into the list
    of all issues, until then the project page is one click away;
- reactions as a sign of demand: 1 of 94 recommended issues has five or more thumbs up;
- issues blocked by others (GitHub's own field): none among 901;
- issues written by bots: 6 of 901, none recommended;
- checking an issue again when it is opened: all 100 were still open a few hours after the last refresh
  (already left out for the module `repositories`);
- a language model that explains the issue or suggests first steps: future scope (Phase 6);
- a ready-made first comment: left out for the module `developers` for the same reason, maintainers get
  many copied ones;
- already listed elsewhere: another issue instead of one with a pull request (module `repositories`),
  evaluation of issues (§3, K-3), answer times of maintainers (§2).

## Module `repositories` 🟡 (v0.12.86)

Explored and reviewed 2026-12-29 from the code (backend app, `services/repositories/`,
`services/discovery/`), the specs, the backlog, the local database, the ranking code run read-only on
stored projects, and questions to the GitHub API about the 40 projects of the one real pool. One
developer's pool, so the numbers are an indication. Of 16 ideas 10 were left; they were built as eight
changes (the `repositories` rows above), two of which still wait for the owner's judging. What was
measured is in the designs of those changes.

Considered and left out:

- removed in the review of 2026-12-29:
  - choosing what to analyze by comparing topics with the profile first: it says almost nothing about the
    later score (correlation 0.12 over 374 projects; the best quarter by topics scores 0.59, the worst
    0.57). What counts is in the languages and dependencies, which only the analysis reads;
  - reading rules out of the contributing guide: of 7 hits for AI only 3 or so were rules (others named an
    AI service the project uses), and "open an issue first" was wrong about as often. A false rule is
    worse than none; the link above does the job;
  - clearing out unused repositories: 1,392 of 1,447 rows, but only about 45 MB, public data, and the idea
    above wants to use them. Reconsider if the app is hosted;
  - searching for projects that look for maintainers: the search is precise, but at least 7 of the 46
    hits say that they are unmaintained or only kept alive. A first contribution there may never get a
    review;
  - activity without bots: 182 of 1,010 merged pull requests are a bot's, and no label of the 40 projects
    changes without them;
  - links to pull requests of others as examples: GitHub's own list shows them (`is:pr is:merged`);
  - the snapshot history: moved to "Stored activity" (§16), which it belongs to;
- checking an issue again when the user opens it: all 100 recommended issues were still open, about an
  hour after they were fetched, and issues are refreshed every 6 hours;
- more pages per query, or `sort=updated`: pages 2 and 3 continue along the same edge, and sorting by
  update brings whatever was touched last;
- different refresh times for quiet and busy projects: unchanged answers cost no quota;
- already listed elsewhere: lists and course material in the pool (§11), acting on the search yield
  (§12), upstream dependencies, similar and starred repositories (§6), GraphQL (module `github`).

## Module `developers` ✅ (v0.12.85)

Explored and reviewed 2026-12-29 from the code (`services/profiling/`, the profile page), the specs
(`developer-profile`, `skill-detection`, `interest-detection`), the backlog and the local database (one
profile, 39 candidates, 1,252 stored projects). Of 17 ideas 8 were left, some of them merged; all
shipped as seven changes (the `developers` rows above), except stated skills (§1). The benchmark cannot
judge changes of the evidence, because it starts from finished skills: those were compared on the one
real profile.

Considered and left out:

- removed in the review of 2026-12-29:
  - noticing outdated profiles: `reanalyze_profiles` renews every profile without asking GitHub for the
    analysis, and every sync does it too. It is a step after a release, not a feature. Reconsider with
    many users;
  - what changed since the last refresh: skills rarely change between two refreshes, and since v0.12.84
    new recommendations are marked "New" and the page says when results are ready;
  - interests that skills imply: in the real profile it would add none, and Docker or AWS in a project
    does not show an interest in DevOps or cloud;
  - a text to introduce oneself in a first comment: maintainers get many such copied comments, and one
    more template would hurt the user's chances rather than help;
  - what your matches ask for: in the 39 candidates the most common missing skill is Shell (21), then
    Pydantic (6), and nothing else is in more than 4. The candidates are found through the user's own
    skills, so they cannot show what is missing;
  - neighbouring skills (Django and Flask): no candidate has only unknown frameworks, for the same
    reason. It would first need searches for the neighbours; learning goals do that by the user's choice;
  - reading "learning" in the README as an idea of its own: now part of the learning goals;
- a history of all past profiles: each version is more personal data to keep, without a use;
- a public profile page or badge: it turns a private matching aid into a claim of skill, which the product
  avoids (evidence, not expertise);
- showing the experience level: decided against in the specification;
- counting several signs from one repository as one: only Celery in the real profile would move, from 0.78
  to 0.64;
- languages with very little code: 7 of 37 language entries are under 2 KB, and none of them passes the
  10% rule, so none is evidence;
- detecting skills with a language model: future scope (Phase 6);
- already listed elsewhere: time decay and rare skills (§1), periodic resync (§9), starred repositories
  (§6), the layout of the profile page (§18).

## Module `jobs` ✅ (v0.12.84)

Explored and reviewed 2026-12-28 from the code (backend app, `services/jobs.py`,
`services/job_guard.py`, `services/github/retry.py`, `features/sync`, `features/discovery`), the
`sync-jobs` spec, the backlog and Celery's own code. All its ideas shipped (the `jobs` rows above).
Measured on the local database (one user, 3 jobs, so only an indication): sync 77 s with 2 attempts,
discovery 124 s, generation 0.5 s, no time in the queue, at most 9.5 KB of metadata per job.

Considered and left out:

- a workflow engine or Celery chains: the follow-up is committed with the job's end, which a chain
  cannot promise;
- a time limit per job: Celery's limits do not work in the thread pool, and each request and wait is
  already bounded;
- a cooldown after failed syncs: accepted as it is (JOB-9);
- continuing a failed sync where it stopped: a new one costs no quota for unchanged data;
- already listed elsewhere: periodic resync (§9), stopping recovery at the first broker refusal (§15);
- removed in the 2026-12-28 review:
  - trying a failed discovery again without a new sync: when GitHub does not answer, the job's own
    retries last about 7 minutes, longer than the sync cooldown (5), so Refresh works again by then and
    costs seconds. After a long rate limit an early try fails too: the time in the first idea is what
    helps;
  - handing jobs back when a worker stops: `npm run stop` ends the worker by force, so no code of it
    runs (Ctrl+C leaves it a short grace), and there is no hosted deployment. A stalled sync can already
    be replaced with Refresh after 10 minutes. Reconsider with a deployment;
  - a job report: with one user there is nothing to add up, the admin lists the jobs, and the columns
    stay for later ("Observability", §5);
  - deleting old finished jobs: about 10 KB per refresh is no problem, the privacy page names the job
    history, and pages, freshness and data versions read old rows. Reconsider if the app is hosted;
  - one id per refresh: only the job report would have used it;
  - one status request: each status carries its own card's data (pool, last run), so merging them saves
    a few local requests and changes the API;
  - a stop button: a refresh takes minutes at most, and a changed choice of repositories already runs
    the analysis again;
  - about how long it takes: already in §18 (onboarding); a fixed sentence does it;
  - pausing all jobs together when GitHub is down: only with many users at once.

## Module `github` ✅ (v0.12.83 to v0.12.85)

Explored and reviewed 2026-12-26 from the code (backend app, `services/github/`), the
`github-data-sync` spec, the backlog and GitHub's current API documentation. The shipped ideas are
the `github` rows above; the last two, on contributed topics and on the files of pull requests, were
added in the review of 2026-12-29 and shipped in v0.12.85.

Measured on 2026-12-27 (`github_usage_report`, one real account, nothing cached): a sync of 14
repositories sent 52 requests in 40 s, the discovery after it 206 in 89 s for 39 repositories. That
is 258 of the 5,000 requests an hour, with no rate limit. A second refresh four minutes later sent 24
(22 of them answered 304, which cost no quota) in 13 s, and 20 searches in 39 s. Two ideas were
dropped for that reason:

- waiting for the hourly limit instead of failing: one user does not get near it;
- skipping languages that did not change: it would save no quota, only a few seconds of background
  work (14 of the 24 requests), and needs its own mark on the repository.

Considered and left out:

- private repositories (needs the broad `repo` scope; the app promises public data only), webhooks
  for the user's repositories (needs write access or a GitHub App), and periodic resync and starred
  repositories (already §9 and §6);
- removed in the 2026-12-28 review, both parts of "Contribution history":
  - a "Your contributions" list of projects: the evidence of each skill already names the project,
    its number of merged pull requests and the last date. The useful part is kept as "Say where the
    user has already contributed";
  - a list of every pull request with its title: GitHub shows the same list, complete and current
    (`is:pr author:@me is:merged`). Its one new use, which recommended projects led to a merged pull
    request, needs no table and is kept as "Count merged contributions in `feedback_report`";
- removed in the 2026-12-26 review:
  - syncing through GraphQL: a second API with its own limit, errors inside a 200 answer and no
    ETags, to save at most about 100 of 5,000 requests. Skipping unchanged repositories does it
    with the client we have;
  - counting reviews and opened issues: opening an issue shows use, not skill, and people who
    review other projects' code are rarely looking for a first contribution. Each kind would need a
    search, a weight and a privacy-page line;
  - marking the account after a rejected token: only the user starts jobs that use the token, such
    a job ends at its first request, and since v0.12.82 the pages offer the sign-in and signing in
    starts a new sync;
  - a randomized "bad GitHub day" test: failing each request in turn covers the same ground and
    always repeats; it is part of "Build the profile from what arrived".

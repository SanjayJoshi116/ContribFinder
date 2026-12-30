# Ideas

Gap analysis from 2026-10-20 (v0.12.4), with later rounds added 2026-10-21 to 2026-10-27
(v0.12.7–v0.12.35), 2026-11-03 (v0.12.54, v0.12.57)
and 2026-12-25 to 2026-12-30 (v0.12.81–v0.12.87, §19 and the module ideas). Nothing here is planned yet: each idea needs an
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

Not ranked yet: the open ideas of `repositories`, `issues`, `recommendations`, `feedback` and `core` (below), acting on the discovery
yield report† (§12, needs runs), intervals on the feedback-report shares (§4, needs traffic), dismiss reasons against grades (§4, needs real-developer grades),
label bands† (§4), time decay on skill evidence† (§1), pooling bias (§3), accessibility and
observability (§5), interface revamp (§18, owner request; design direction first).

## Modules

Every module of the project, as of 2026-12-30 (v0.12.87).
The numbered sections (§) are grouped by topic. Ideas found by exploring one module are listed
after the tables, as P1 to P3: P1 = a gap in what the app does or promises today, P2 = clear value
for users or operation, P3 = a larger bet or a small extra. ✅ = explored, and its P1 and P2 ideas
shipped (details at the end of "Shipped"). So far explored: `accounts` ✅, `github` ✅,
`jobs` ✅ and `developers` ✅; the ideas of `repositories` are
built, two of them not judged yet (below), and so are those of `issues`, three of them not
judged yet (below). `recommendations`, `feedback` and `core` are explored;
none of their ideas is built yet (below).

**Backend apps** (`apps/backend/`)

| Module | What it holds |
|---|---|
| `accounts` ✅ | users, sign-in and session, audit events, data deletion endpoints |
| `github` ✅ | GitHub account and profile, sync task |
| `jobs` ✅ | tracked background jobs, sync status, data versions, job recovery |
| `developers` ✅ | developer profile, skills, interests and their evidence |
| `repositories` | shared repository data, candidate pool, discovery |
| `issues` | shared issues and their analysis, recommended issues |
| `recommendations` | scoring configurations, recommendations and reasons, keyword search |
| `feedback` | feedback events, saved and dismissed repositories |
| `core` | health, authentication class, error views, checks, throttling, security policy, admin bases |
| `config` | settings, URLs, Celery, error format |
| `evaluation` | benchmark, holdout and baseline data (no code) |
| `e2e` | seed data for the browser tests |

**Backend services** (`apps/backend/services/`)

| Module | What it holds |
|---|---|
| `github` | OAuth, API client, sync, repository storage, typed errors |
| `profiling` | skills, interests, experience and summary from the evidence |
| `discovery` | search queries, filters, pool order, search yield |
| `keyword_search` | keyword rules and queries, search run |
| `repositories` | repository analysis, lifecycle, staleness, refresh backlog, setup facts |
| `issues` | label normalization, type and difficulty, technologies |
| `matching` | feature loading and match signals |
| `ranking` | pipeline, score, explanations, generation, freshness, activation |
| `evaluation` | benchmark runs, metrics, judging sheets, feedback report |
| single files | accounts, sessions, audit, encryption, data deletion, data versions, jobs, job guard, job progress, locks, dispatch, errors, feedback, text |

**Frontend** (`apps/frontend/src/`)

| Module | What it holds |
|---|---|
| `features/auth` | sign-in guard and errors, return path, and the parts of the account page (disconnect, devices, "Your data") |
| `features/sync` | sync progress, repository and contribution lists (with the choice of what counts), tab title |
| `features/profile` | skills, interests, languages, evidence, hidden entries, learning goals |
| `features/discovery` | discovery status card |
| `features/recommendations` | list, filters, cards, detail page |
| `features/issues` | issue detail page |
| `features/feedback` | save and dismiss actions, saved and hidden projects |
| `features/search` | keyword search page |
| `features/sample` | public sample page |
| `app`, `api`, `routes`, `components`, `lib` | query client and session, API client and generated types, pages, shared components, formatting |

**Tooling**

| Module | What it holds |
|---|---|
| `scripts/` | start, stop and setup runners, version check, dependency audit |
| `apps/frontend/tools/api-types` | API type generator |
| `.github/` | CI, dependency audit, weekly GitHub API check, Dependabot |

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

## Module `recommendations`: open ideas

Explored 2026-12-29 from the code (backend app, `services/ranking/`, `services/matching/`,
`services/keyword_search/`, `features/recommendations`, `features/search`), the specs, the local database (one
profile, 40 recommendations, no feedback events yet) and trial weights on `benchmark-v1` in memory. One developer's
list, so the numbers are an indication. Not reviewed by the owner yet.

**P1: gaps in what the app does or promises today**

- **Show on the card what sets the project apart.** A card shows the three reasons that add most to the score, and
  those are nearly always the same kinds: 22 of 40 cards show skill, language and activity, in that order. The first two
  both name the main language, and activity is in the card's footer again. The reason about matching issues exists for 27
  projects and is on none of the cards. Let the card choose three reasons that differ (what you share, what is
  open to work on, one more) and keep the full list, in order of contribution, on the project page. Display only: score,
  order and stored reasons stay. Belongs with the card of §18, but does not have to wait for it.
- **Let a search result lead somewhere.** A result of the GitHub search can only be opened on GitHub. It cannot be
  saved or hidden, because both work through a recommendation, and it says "3 relevant issues" without a way to see
  which. The issues were already matched, only their number is stored. Store them with the result, and allow saving and
  hiding by repository (hiding already works that way in the service). Saved projects are refreshed since v0.12.86, so
  a saved result stays current. The search still never writes the candidate pool.
- **One page per project; saved projects keep their match.** The project page belongs to a recommendation: when the
  project leaves the list, the page and every link to it end in "no longer exists". A saved project then says "it no longer
  fits your latest profile or the project changed", which can be untrue: a candidate also leaves the pool because no
  search has found it for 30 days, or because of the pool's limit. Rank saved projects with the active configuration too, as
  the search does with its results, show their label and reasons, and state the real cause. A page by repository
  would then serve recommendations, search results and saved projects alike. Largest of the three; could follow the one above.

**P2: clear value**

- **"Start here".** The list offers 40 projects and leaves the choice to the user. Above it, one project
  with one issue: the best ranked project with a matching issue that has no known open pull request, no recent
  offer, and a difficulty that fits. Everything needed is stored (17 of the first 20 projects have a matching issue).
  "Show another" goes to the next one. Not a new score: a rule over the existing order, and the card says which rule.
- **Let the user choose the order.** One order serves every purpose today. Offer "Best match" (default), "Easiest to
  start" (issues, difficulty, contribution guide) and "Closest to your interests", sorted from the signal values each
  recommendation already stores. It would really change the list: the first ten by "easiest to start" share 3 projects
  with the first ten today, by interests 4. No benchmark needed while the default stays; signal values stay internal.
- **Say what does not fit.** Reasons only speak in favour. A short line such as "No matching open issues" or "Partly in
  Rust, which is not in your profile" makes the rest more believable and saves a click. From the same computed signals, and
  only for what is known: a missing snapshot is "unknown", never a drawback. 14 of the 40 projects would have such a
  line.
- **Try a configuration on a real list before activating it.** `evaluate_ranking` knows only the benchmark. A read-only
  command that ranks one stored pool with two configurations and prints what enters, leaves and moves, with the
  signal responsible, shows the owner what users would see. `rank_stored` already does the ranking.
- **More weight for frameworks†.** A trial with framework 0.20 (now 0.10) and language 0.05 (now 0.15) raised NDCG@10
  from 0.9661 to 0.9685, the other metrics unchanged. One trial and a tiny difference, so only a hint; related to rare
  technologies (§1, IDF). HTML or CSS is named in the skill reason of 19 of 40 projects, which says little about
  a fit. Needs a new version and `holdout-v4`.
- **Labels that tell projects apart†.** All of the first 20 projects are "Strong", 25 of 40 in total, and the minimum
  score never left anything out: in all five stored generations every candidate was kept (lowest score 0.33, minimum 0.10).
  On the benchmark the labels agree with the grades (18 of 22 "Strong" are graded 2), so first judge a real list. This
  is evidence for "Move the label bands" (§4), not a second idea.

**P3: larger bets and small extras**

- **Follow a keyword.** A search is forgotten with the next one. Let the user keep one or two keywords that every
  discovery also searches for, with "Found through your keyword" as the source. The user's choice, like a learning
  goal, so it does not break the rule that a search leaves the recommendations alone; the spec has to say so.
- **"Never show me ..."** The only way to say no is hiding projects one at a time. After "Too big" or "Not my stack", offer a
  rule the user can see and remove: no large projects, none mainly in PHP. Explicit rules, no learning from
  behaviour. Plan it with stated preferences (§1).
- **Compare two configurations with real use.** Mix the lists of two configurations and count whose projects are saved or
  opened (interleaving). It needs far fewer users than showing each group its own list, and no judging. Only
  worth it with several active users; today there is no feedback event at all.

Considered and left out:

- counting each technology once: main languages and frameworks count in two signals, which looks like a mistake, but the
  benchmark prefers it. NDCG@10 falls from 0.9661 to 0.9646 without the language signal, to 0.9593 without the framework
  signal and to 0.9312 without both, their weight moved to the skills;
- a cap per owner: the 40 projects have 40 different owners (stays in §1 for larger pools);
- a history of past lists, or what changed since the last one: new projects are marked, and the real cause for a
  saved project (P1) is the part that matters;
- showing the score or a share of fit: decided against (match labels only);
- a language model that writes the reasons: future scope (Phase 6), and reasons come only from computed signals.

## Module `feedback`: open ideas

Explored 2026-12-29 from the code (backend app, `services/feedback.py`, `services/evaluation/feedback_report.py`,
`features/feedback`), the spec `recommendation-feedback`, the backlog and the local database, which holds no feedback event,
save or dismissal yet: nothing here could be measured, everything comes from reading. No idea changes the ranking.
Not reviewed by the owner yet.

**P1: gaps in what the app does or promises today**

- **Undo puts everything back.** Hiding a saved project also removes the save, and Undo (or Restore) only takes back the
  hiding: the save is lost, without a word. The project also returns as a new recommendation, so it can be marked "New"
  seconds after the user hid it. Remember on the hidden entry that the project was saved (and since when it was
  recommended), and put both back. Decide in the spec whether a Restore weeks later does the same.
- **Do not count "Already know it" as a bad match.** The report counts every dismissal against the configuration, also this
  one, which rather says that the match was right. "Too big" and "Inactive" are about the project, not about the
  fit to the skills. Leave "Already know it" out of the shares (counted apart, as merged contributions are) and
  show the share with and without the other two. Report only; best done before there is data to compare.
- **Keep what an event was about.** An event stores label, rank and configuration, but not the signal values, and the next
  generation overwrites those. Nobody can later ask which signal led to the hidden projects. The same holds for an opened
  issue: its type and difficulty are gone when it closes. Copy both into the event, internal and deleted with
  it. Small, but what is not stored now cannot be recovered; the privacy page's line on feedback events needs a check.

**P2: clear value**

- **Let a reason do something.** Today the user answers "Not my stack" and nothing follows. Offer the next step in the notice that
  already carries Undo: for "Not my stack", the technologies that made the match, each with "Hide this skill" (hiding
  exists since v0.12.85); for "Too big", the size filter; for "Inactive", what we saw and when. Nothing happens by itself, so
  the promise that reasons never change the ranking holds. Also ask there: reasons sit behind a small arrow
  next to Dismiss, and once a project is hidden none can be added.
- **Hide an issue.** Only whole projects can be hidden. An issue the user has read and does not want keeps one of the five
  places of its project until it closes. "Not this one" would let the next matching issue move up. It would also be the first
  feedback on issues beyond opening them, which their evaluation lacks (§3, K-3).
- **Saved projects as a list to work from.** A saved entry shows one reason and the activity, but no issues, although
  working on one is why it was saved. Show the number of matching issues with a link, and how many came since the save. For
  projects outside the recommendations it needs their match first (module `recommendations`, P1).
- **Hidden entries one can recognize.** The hidden list shows a name and maybe a reason. Weeks later nobody knows what
  `owner/name` was: add the description, the date and the GitHub link (the API sends all three). After Restore the entry
  just disappears: say that the project returns only if a search still finds it and it still fits. The look belongs to §18.
- **Record every way to GitHub.** Three links record nothing: "Open on GitHub" on the saved page, the contributing guide
  (perhaps the clearest sign of interest there is) and search results. The first can use the existing event while the
  project is recommended; the guide needs a new action; search results have no recommendation, so leave them out of the shares.
- **Use the views.** Views are stored and only counted. "Of the projects opened here, how many were then saved, opened on GitHub, hidden or
  left alone" needs no new data and shows what the shares cannot: projects that looked right on the card and lost the
  user on the page. Per label and configuration, in the same report.

**P3: larger bets and small extras**

- **Go through the list one by one.** One project at a time with Keep, Hide and Skip, also by keyboard. 40 cards become 40
  short decisions, and new projects after a refresh a handful. The owner's own round would be the first real feedback.
  It does not replace blind judging: label and order are visible.
- **Ask how it went.** Some time after an issue was opened, one quiet question on the dashboard: "Did you work on this?" with
  "Merged", "Waiting", "No answer" and "Did not start". A sync only sees merged pull requests; "no answer" is what the
  contribution-success signals (§2) lack. Plan it with contribution tracking (roadmap).
- **From feedback to grades.** A hidden "Not my stack" suggests grade 0, a saved project with a merged pull request
  grade 2. Offer them as a separate, marked set next to the blind grades of `benchmark-v2`, never mixed in: users only
  react to what was ranked high. Goes further than "Dismiss reasons against grades" (§4).
- **Say when the reason no longer holds.** A project hidden as "Inactive" may be active again. Show its current activity in the
  hidden list, never bring it back by itself. Hidden projects are no longer refreshed for the user who hid them, so this
  needs an occasional request for those few.
- **Know what was on screen.** The report cannot tell a project nobody liked from one nobody saw. The furthest list page opened per
  generation would be enough; no tracking of single cards.

Considered and left out:

- learning weights from clicks: on the roadmap as post-MVP, against "feedback never changes the ranking" today, and there
  is no data. The P1 idea on events only keeps the way open;
- thumbs up and down next to Save and Dismiss: two more buttons that say the same;
- recording each card that scrolls into view: a lot of events about a person for little (see "Know what was on screen");
- notes and folders for saved projects: nobody has saved one yet;
- "others also saved": needs many users, and shows one user's interest to another;
- a retention period for events: they are the user's own, deleted with their data, and the report needs old ones. Reconsider if
  the app is hosted;
- rules such as "no large projects": listed as "Never show me ..." (module `recommendations`, P3);
- already listed elsewhere: intervals on the shares (§4), the old unsave endpoint (§15), own list actions without a second refetch
  (§14), similar projects from saves (§6).

## Module `core`: open ideas

Explored 2026-12-29 from the code (`core/`, `config/`), the spec `api-platform`, the backlog, and by trying things out
read-only on the local installation: log masking with sample lines, response headers, and the health answer. No idea changes
the ranking. The app is not hosted yet, so ideas about a deployment are marked (hosted): they matter before the
first one, not today. Not reviewed by the owner yet.

**P1: gaps in what the app does or promises today**

- **Health must not take a working app out of service (hosted).** Without Redis the app still answers: sessions and pages come from
  PostgreSQL and limits count in memory (spec "API availability without the cache"). But the health answer is then 503, so a load
  balancer that follows it removes every web server at once, and a slow cache becomes a full outage. The spec already avoids this
  for a stopped worker. Let the status code depend on the database only and keep "degraded" and `redis: unavailable` in the
  answer for monitoring. Changes the scenario "A dependency is down".
- **Mask what the log filter misses.** Tried with sample lines: a password inside an address
  (`postgres://user:password@host`, `redis://:password@host`), `password: ...` and a plain `token=...` or `"token": "..."` pass
  unmasked. The filter is only the second line of defence and no leak is known, but connection addresses are what database and
  Redis errors tend to carry. The other way round it hides harmless values that help to find a fault: `error_code=rate_limited`,
  `status_code=404` and `exit_code=1` come out as `[REDACTED]`, because every name ending in "code" or "state" counts.
  Mask those two only as whole names and as the OAuth names, and keep both lists as a test.
- **Limit sign-in attempts at the admin.** The limits belong to the API framework, and `/admin/login/` is a plain Django page: a
  password can be tried there without any limit, and a failed attempt is not in the audit trail. It is the only
  password in the app and opens every user's data. Use the "auth" limit there and record failures; for a hosted app also a
  switch that leaves the admin out of the public server.
- **Check the request limits at startup.** `THROTTLE_ANON`, `THROTTLE_USER` and `THROTTLE_AUTH` are the only limits without
  a system check (all 61 numeric settings have one). A typing error such as `60 per minute` passes the start, and then
  creating the limit fails, on every API request. One more check.

**P2: clear value**

- **A number for every error.** "An unexpected error occurred" cannot be matched to a log line. Give each request a short random id, put
  it in its log lines, in a response header and in the error answer, and show it with a failed page. For jobs the
  same with the job id, so that all lines of one discovery can be found among four parallel threads. The id says nothing
  about the user. The most useful step of "Observability" (§5) that needs no service.
- **Say when the database is behind the code.** Right now nine migrations of the working copy are not applied to the local
  database: pages that read the new columns would fail, while health calls the database "ok". `npm start` migrates first, but the
  production image starts without migrating and nothing notices. Production should refuse to start, as for a wrong
  setting, and health should say "migrations pending" as information. Allow a database that is ahead, or a rollback
  cannot start.
- **Do not let browsers and proxies keep personal answers.** API answers carry no `Cache-Control`. They hold the profile, saved
  projects and account data; after signing out on a shared computer a copy may remain. `private, no-store` on
  every API answer, in the place where the security policy is set. The app keeps its data in memory, so nothing gets slower.
- **Each module checks its own settings.** `core/checks.py` has 490 lines and imports from profiling, issues, discovery,
  repositories, developers and GitHub, so the module at the bottom depends on nearly all others. Keep the rules (`_rule_errors`,
  `_keys_errors`) in `core` and move each check to the app that owns the setting; check ids stay. And turn "a
  new numeric setting needs a check" from a rule in CLAUDE.md into a test: comparing names takes a few lines and passes today.

**P3: larger bets and small extras**

- **Last run of every periodic task.** Health knows only the job recovery. Refreshing projects, generating recommendations and the
  deletion of old audit addresses, which the privacy page promises, could fail for weeks unseen. Record the last success
  of each of the six, and list them in the admin or a command rather than in the public answer.
- **Log requests that take too long.** One line with the route, status, time and number of queries when a request passes a limit, say one
  second. No addresses with ids or keywords. Shows a slow page before a user reports it; needs no service.
- **One "is everything all right?" command.** Migrations, settings, database, Redis, scheduler, last runs and failed jobs in
  one answer with what to do next, for `npm run manage -- doctor`. Mostly the ideas above, put together.
- **Logs a program can read (hosted).** An option for one JSON object per line, with the request id. Only when something
  collects them.
- **Explain "too many requests".** The API sends the waiting time, but pages answer with "Please refresh the page", which adds
  requests. Say "Wait a moment" with the time, as search and refresh do for their own waits. Rare at 300 a minute.

Considered and left out:

- 503 instead of 500 when the database is down: the app treats both the same and tries again;
- masking in the request log of the development server: tried, its lines already pass the filter;
- moving `config/exceptions.py` to `core`: tidier, but touches many imports for no effect;
- several health addresses (alive, ready): the first idea solves it with one. Reconsider with Kubernetes, which is ruled out;
- a `Permissions-Policy` header: the pages load no foreign code that could ask for camera or location;
- feature switches: settings and versioned scoring configurations cover today's needs;
- Sentry, Prometheus and Grafana: post-MVP on the roadmap;
- already listed elsewhere: GitHub budget across users, accessibility (§5), errors for pages the browser navigates to (§15).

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
    (search, account, sample).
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
  reader names; Playwright plus an axe check per page.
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
- **Accessibility.** Not covered by any spec or backlog row.
- **Observability.** Stage latencies, failure-rate trends (post-MVP: Sentry/Prometheus).
- **Public repository, what is left** (public since 2026-11-16; history in `Bug_Backlog.md`
  batches 55 and 75). Optional: `CODE_OF_CONDUCT.md`, issue and pull request templates (GitHub's
  community profile was at 71%), and CodeQL among the ruleset's required checks once it stays quiet.

## Evaluation

### 3. Evaluation rigor

- **Significance gate.** Whether the improvement rule should also require a marked NDCG@10
  bootstrap interval (the intervals are printed since v0.12.19; v2's NDCG@10 +0.0195 is
  [-0.0023, +0.0501]). Decide once real developers make the benchmark larger (K-1, optional); with
  six developers a gate would refuse almost every change.
- **Inter-rater agreement.** Single judge today. A second judge on about 10 rows (Cohen's κ)
  shows whether the grades mean anything.
- **Pooling bias.** Only candidates discovery found get judged; unjudged = irrelevant, so a
  config that surfaces new good repos is penalized.
- **Discovery recall.** Evaluation starts from a fixed pool, so discovery misses are invisible.
  Add a stage metric: of the judged-relevant repos, how many did discovery find?
- **Issue-level evaluation** (K-3, already tracked).

---

# Ranking-visible (must win on the benchmark)

## Ranking and matching

### 1. Matching techniques

- **Specificity weighting (IDF).** `skill_match` (`services/matching/signals.py`) is coverage ×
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
  a goal from README lines such as "currently learning Rust", which count as knowing Rust today.

### 2. Contribution-success signals

Openness is currently CONTRIBUTING plus labels plus templates. Signals that better predict a
merged first contribution:

| Signal | Status | Source |
|---|---|---|
| Maintainer responsiveness (median time to first reply on issues/PRs) | missing | issue/PR timeline |
| Outside-contributor merge rate | missing | PR search excluding members |
| Issue already being worked on (linked open PR) | missing | assignee is filtered in `services/matching/issues.py`; linked PRs are not |
| Issue heat (many comments, unassigned = contested or blocked) | missing | `comments` already on the payload |
| Last maintainer activity on the issue | missing | issue timeline |

Show them as observable facts ("Maintainers usually reply within 3 days"), never "friendly"
(invariant §3.7). Measure the GitHub API cost per repo against the discovery budget first. The
merge rate (as newcomers) and the linked pull requests need no extra request
(module `repositories`, 2026-12-29).

## Retrieval

Ranking only reorders what discovery finds. All four strategies (`services/discovery/queries.py`)
are keyword search; qualifiers are only `archived/fork/pushed/stars/-user`. Retrieval changes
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

- **Opportunity qualifiers.** GitHub search supports `good-first-issues:>0` and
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
- **Dismiss reasons against grades.** Compare the reasons users give with K-1 grades of 0: do
  "not my stack" dismissals match what a judge grades irrelevant?
- **Move the label bands†.** If real use shows the labels out of order (calibration verdict),
  change `params.bands`; a ranking change, so it goes through `evaluate_ranking`.

---

# Shipped

Newest first.

| Idea | § | Shipped in |
|---|---|---|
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

## Module `issues` (v0.12.87)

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

## Module `repositories` (v0.12.86)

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

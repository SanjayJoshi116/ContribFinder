# ContribFinder

Finds open-source repositories and issues that match a developer's demonstrated skills and
interests. It builds an evidence-backed profile from GitHub and explains every recommendation.

**Version 0.12.89** (a production start that names what is wrong, judging tools, browser tests for every page; MVP+). After signing in with
GitHub, your public profile, README, repositories, dependencies and contributions are synced in
the background and turned into an evidence-backed profile: skills (with the evidence behind each),
interests and languages. You choose which of your repositories and
contributions count, hide skills or interests that are wrong, and can name up to three technologies
you want to learn. From that profile ContribFinder finds and analyzes candidate projects,
then ranks them with deterministic, versioned scoring and shows each recommendation with a match
label (Strong, Good, Partial) and the reasons behind it, never a percentage. You can save or
dismiss projects (optionally saying why: not my stack, too big, inactive, already know it), also those a
GitHub search found; saved projects keep showing whether they still match. You can
refresh everything, and delete your GitHub data or your account at any time
(see the in-app privacy page). Each recommendation also lists the open issues that fit you, with
their contribution type and an estimated difficulty (or "Not enough evidence"), and what was
found at the project's root to help you set it up (CI, tests, a dev container, Docker Compose;
shown, never scored). The page "Issues" lists all of these issues together. You can search your recommendations, or search GitHub by keyword: the
keyword finds projects, your profile decides which ones fit. The same search takes one project
(`owner/name` or its GitHub address) and says whether it matches, or why not. When GitHub answers only in
part, the page says that projects may be missing. Ranking changes
are measured offline on a hand-judged benchmark before they count as improvements (see
"Evaluating a ranking change"). Semantic matching comes later.

- Stack: Django + DRF + Celery + PostgreSQL (+ Redis), React 19 + TypeScript + Vite.
- What's shipped and planned: [`features.txt`](features.txt). Release notes: [`CHANGELOG.md`](CHANGELOG.md).
  Unplanned ideas (gap analysis): [`ideas.md`](ideas.md).
- Requirements: `Software Requirements Specification - 2.txt` (authoritative) and `- 1.txt`,
  kept outside the repository (gitignored); `CLAUDE.md` and `openspec/specs/` carry what was
  built from them.
- License: [MIT](LICENSE). Security reports: [`SECURITY.md`](SECURITY.md). Contributing:
  [`CONTRIBUTING.md`](CONTRIBUTING.md).
- Engineering guide and roadmap: [`CLAUDE.md`](CLAUDE.md). Specs: `openspec/specs/`; archived
  changes: `openspec/changes/archive/`.

## Screenshots

Taken from v0.12.84; the interface is being redesigned, so newer versions may look different.

**Dashboard:** the evidence-backed profile summary, then recommended projects with filters,
match labels and reasons.

![Dashboard with profile summary, filters and recommended projects](docs/screenshots/dashboard.png)

**Recommendation detail:** why a project matches, its technologies, and open issues that fit,
each with a contribution type and an estimated difficulty.

![Recommendation detail with match reasons and relevant issues](docs/screenshots/detail.png)

| Skills and their evidence | Saved and hidden projects |
|---|---|
| ![Skills grouped by kind, each with an evidence bar and its sources](docs/screenshots/skills.png) | ![Saved projects and a hidden project with its dismiss reason](docs/screenshots/saved.png) |

## 1. Register a GitHub OAuth App

GitHub → Settings → Developer settings → OAuth Apps → **New OAuth App**

| Field | Value |
|---|---|
| Homepage URL | `http://localhost:5173` |
| Authorization callback URL | `http://localhost:5173/api/v1/auth/github/callback` |

Copy the **Client ID** and generate a **Client secret**. ContribFinder requests no OAuth scopes;
it reads public data only.

Apps registered from 2027-01-05 on get GitHub tokens that expire after 8 hours; older apps can turn
this on in their settings. Both kinds are supported: ContribFinder renews an expiring token in the
background. A real app's expiring tokens are stored at sign-in; a refused renewal and revoking an
expired token are so far tested with mocked answers only. After 6 months without use the user signs
in again.

## 2a. Run locally (no Docker)

Requires Python 3.12+, [uv](https://docs.astral.sh/uv/) (`python -m pip install uv` works too; it
doesn't need to be on PATH, and you can set `UV_BIN` to point at it),
Node 24, a local PostgreSQL and, for background jobs, Redis. On Windows, Redis runs inside WSL
(Ubuntu); `npm start` starts it for you. Without Redis the cache is in-process and background
tasks run inline, so GitHub syncs block the request.

Create the database once. `psql` prompts for the `postgres` password:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h localhost -c "CREATE ROLE contribfinder LOGIN PASSWORD 'contribfinder' CREATEDB;" -c "CREATE DATABASE contribfinder OWNER contribfinder;"
```

`CREATEDB` lets the test suite create its own `test_contribfinder` database.

Install Redis in WSL once (runs as root, so no sudo password is needed):

```powershell
wsl -d Ubuntu -u root -- apt-get install -y redis-server
```

ContribFinder uses Redis database 1 (`REDIS_URL=redis://localhost:6379/1`), so it doesn't touch
anything else stored in that Redis.

Then:

```bash
npm install        # root: installs the dev runner
npm run setup      # creates .env with generated secrets, installs deps, runs migrations
```

Add `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` from step 1 to `.env`, then:

```bash
npm start          # WSL Redis + Django :8000 + Celery worker + Celery beat + Vite :5173 (proxies /api)
npm run stop       # stop the stack from another prompt (Ctrl+C in its own console also works)
```

Each runner records its process id in the gitignored `.run/` folder (the Redis runner also records
the `wsl.exe` keep-alive that holds WSL awake). `npm run stop` stops only recorded processes that
still run the recorded program, plus this checkout's Django, Celery and Vite (matched by the
repository path), so another project or a second checkout keeps running; stale records are
discarded. Closing the console window stops the stack too, keep-alive included. Each checkout
keeps its own Celery beat schedule file (named after a hash of the repository path). Stacks
started before 0.12.9 have no records: stop them once with the old `npm run stop` before upgrading.
If the keep-alive session ends while the stack runs, the Redis runner starts a new one and logs the
exit code; after 3 restarts within 5 minutes it gives up and the stack stops.

`.gitattributes` checks text files out with LF on every OS (since 0.12.11), so the format checks
pass on Windows. A Windows checkout made earlier still has CRLF working files: refresh them once,
on a tree with no uncommitted changes (Git Bash):

```bash
git ls-files -z | xargs -0 rm -f && git checkout -- .
```

Celery beat runs the periodic repository jobs: it marks candidate repositories stale and
refreshes them in the background with the OAuth app's client credentials (never a user's
token). Beat also recovers jobs: a job whose worker died (no heartbeat for
`SYNC_STALE_AFTER_SECONDS`) or whose queued task was lost is requeued once, and a job that used
every `SYNC_MAX_ATTEMPTS` ends as `worker_lost`. Without `REDIS_URL` there is no worker or
beat, so those jobs do not run; syncs then run inline in the request and a GitHub error that
would be retried (rate limit, 5xx) fails the job instead. A background refresh that fails
without a retry records the error on the repository and waits `REPO_REFRESH_RETRY_MINUTES`
(60) before the next attempt.

If Redis goes down while the app runs, API reads keep working: sessions live in PostgreSQL, and
request throttling counts in each process's memory for `THROTTLE_CACHE_BACKOFF_SECONDS` (30)
after a Redis error, then tries Redis again. A worker that loses the GitHub response cache keeps
going: requests go out without their ETag condition, and the cache is skipped for
`GITHUB_CACHE_BACKOFF_SECONDS` (30). GitHub responses larger than `GITHUB_ETAG_MAX_BYTES`
(256 KiB) are never cached, so big READMEs do not grow Redis, which also holds the broker.

Open http://localhost:5173. API health: http://localhost:5173/api/v1/health/.

To update: `npm run stop`, pull the new version, `npm run setup` (installs and migrates), then
`npm start`. Stop first: an old process can fail on a migrated database.

Django management commands work from the root without uv on PATH:

```bash
npm run manage -- migrate
npm run manage -- reanalyze_profiles   # rebuild profiles from stored data (no GitHub calls)
```

Profile scoring is configurable in `.env` (`EVIDENCE_WEIGHTS` and friends, see `.env.example`).
Run `reanalyze_profiles` after changing it, and once after updating to 0.12.85, which changes what
counts as evidence. What a learning goal counts for is `LEARNING_GOAL_CONFIDENCE` (default 0.40). A sync
reads the changed files of at most `GITHUB_CONTRIB_MAX_FILE_READS` merged pull requests (default 50),
later syncs the rest. Repository discovery budgets, filters, staleness and
activity thresholds (`DISCOVERY_*`, `REPO_*`, `ACTIVITY_THRESHOLDS`) are configured the same way.
Every search query runs once per star band (`DISCOVERY_STAR_BANDS`, default `DISCOVERY_MIN_STARS`–999
and 1000+), so the pool holds smaller projects as well as the most popular ones;
`DISCOVERY_MAX_QUERIES` counts these requests (default 20). Every second query asks for fewer stars than
the top of the band, since GitHub answers with the most starred first. A run also adds up to
`DISCOVERY_STORED_MATCHES` projects that are already analyzed and rank best for the user (default 10,
0 = none). Repositories without a detected language
are rejected as `not_code`; suspected lists (named `awesome-*` or tagged with a
`DISCOVERY_EXCLUDED_TOPICS` topic) are analyzed once and are `not_code` unless they declare
manifest dependencies.
A keyword search on GitHub analyzes at most `KEYWORD_SEARCH_MAX_REPOSITORIES` projects (default 20)
and can be started once per `KEYWORD_SEARCH_COOLDOWN_SECONDS` (default 300) per user.
A completed sync or re-analysis starts a discovery run automatically, and a completed discovery
starts a recommendation generation (also one that failed for good: it ranks the stored projects). Ranking limits and sizes (`RECOMMENDATION_*`,
`RECOMMENDATIONS_TOP_N`, `REPO_SIZE_THRESHOLDS`) and the view de-duplication window
(`FEEDBACK_VIEW_DEDUP_MINUTES`) are in `.env.example` too, as are the issue fetch budget and
difficulty thresholds (`ISSUES_MAX_PAGES`, `ISSUE_*`). When a repository has more open issues
than that budget, one page per entry label (`ISSUES_ENTRY_LABELS`, default `good first issue`
and `help wanted`) is fetched as well, so its older entry issues are not cut off. Scoring weights and issue matching
parameters live in the active `ScoringConfig` (Django admin); `v2-deterministic` is active.

## Evaluating a ranking change

Ranking changes are measured offline on a fixed benchmark, `apps/backend/evaluation/personas-v2.json`:
eight invented developers, each with the same 40 hand-judged repositories (0 not relevant, 1 relevant,
2 highly relevant). No GitHub calls, no stored data changes. The older `benchmark-v1.json` has pools of
about 11 projects, where even a random order finds most of the relevant ones; it stays for the
recorded results only.

```bash
npm run manage -- evaluate_ranking --config v1-deterministic --config v2-deterministic
npm run manage -- evaluate_ranking --config v2-deterministic --config-file my-config.json --require-improvement
```

It prints Precision@5, Precision@10, Recall@10, MRR and NDCG@10 per configuration (the first is
the baseline, deltas in parentheses) and every developer's top 10 with judgments (`?` = unjudged).
`--config-file` takes `{"weights": ..., "params": ...}` for a configuration not stored yet;
`--json OUT` writes the full report. A configuration counts as an **improvement** only when its
NDCG@10 is higher than the baseline's and no other metric drops by more than `--tolerance`
(0.01); `--require-improvement` exits non-zero otherwise.

With few developers a difference can be one developer's ranking moving, so every configuration
after the baseline also gets a **paired bootstrap** block: per metric, the difference from the
baseline, its 95% interval over developers (10,000 resamples of the developers, with
replacement) and the share of resamples in which it is not better. A `*` marks an interval that
excludes 0. An unmarked difference is inconclusive at this sample size, not zero; with a handful
of developers the interval is a floor on the uncertainty, not a guarantee. The figures are
information only: the improvement rule, `--require-improvement`, activation and `baselines.json`
do not read them. The seed is fixed, so reruns print the same numbers; `--resamples N` and
`--seed N` change them, and `--json` writes them under `comparisons`. On `benchmark-v1`, v2's
NDCG@10 +0.0195 has the interval [-0.0023, +0.0501] (not better in 8.2% of resamples).

Under the configurations it prints three **simple orders** of the same pools: random (the mean of
200 orders), the search rank, and the number of shared technologies. They show how far no knowledge
gets. On `benchmark-v1` they reach NDCG@10 0.69, 0.99 and 0.91, next to 0.97 for v2: the search rank
of an invented developer was invented with the grades, so it says nothing there. `--signals` also
leaves out one signal of the first configuration after the other and says for how many developers
anything changes; a signal that changes nobody (`issue_fit` on `benchmark-v1`) cannot be judged on
that dataset. A developer may have learning goals; they count for 0.40 whatever your `.env` says, and
`--goal-confidence` tries another strength. All of this is information only, like the intervals.

### Previewing a configuration on a real list

```bash
npm run manage -- preview_config --user-id 1 --config-file my-config.json --json ../../reports/preview.json
```

Ranks one user's stored projects with a new configuration (`--config` or `--config-file`) and with
the active one (or `--against VERSION`), and prints which projects would enter, leave, change their
label or move by five places or more, each with the signal whose contribution changed most. It reads
stored data only and gives no verdict: one list never shows that a configuration is better.

### Feedback report

```bash
npm run manage -- feedback_report --since 90
```

Reads the stored feedback events (saves, dismissals, GitHub clicks, views) and reports them per
scoring configuration version and rank bucket (1-5, 6-10, 11-20, 21+): the count of each action,
the number of users, and the **positive share**, saved and opened (repository or issue) out of
those plus dismissed. A project dismissed as "already know it" counts neither way, because that
says nothing against the match. There is no "shown" event, so it is a share of what users decided, not a
click-through rate. Each configuration also gets a **position-adjusted** share, its bucket shares
weighted by one bucket mix common to every configuration in the report, so acting on
higher-ranked items does not by itself make a configuration look better. Groups with fewer than
`--minimum` (10) decisive actions show counts but no share. `--config` picks versions, `--json OUT`
writes the report (put it in the gitignored `reports/` folder: `--json ../../reports/feedback.json`,
since commands run in `apps/backend`). Aggregates only (no user, repository or recommendation
ids); it changes nothing and never affects ranking.

Each configuration also gets one row per **match label** (Strong, Good, Partial) and a
**calibration** verdict: `ordered` when no label's share is below a lower label's, `not ordered
(strong below good)` naming the first pair out of order, or `not enough data` when fewer than two
labels reach the minimum. Label shares are raw, not adjusted for rank, because that is how users
meet the label. Read the verdict with the user counts: a few heavy users can flip it. Changing
the label bands is a ranking change and goes through `evaluate_ranking`.

Each configuration with dismissals also gets a **dismiss reasons** line, for example
`dismiss reasons: inactive 6, not_my_stack 3, none 4` (`none` = dismissed without a reason;
JSON `dismiss_reasons`). No reason other than `already_know` changes a share, and none
affects ranking: "inactive" points at
the activity signal, "not my stack" at the technology signals, for a later ranking change to
check on the benchmark. Dismissals without a recommendation snapshot get their own reasons line
under "Without a recommendation snapshot" (JSON `unattributed_dismiss_reasons`).

`merged contributions` (JSON `merged_contributions`) counts projects where the user's first stored
contribution, with a merged pull request, came after they saved or opened the project. It followed the
feedback; that does not show the feedback caused it. The number is a minimum: contributions after the
user's last sync, or without a click in the app, are not known.

Holdout datasets (`evaluation/holdout-v1.json` to `holdout-v3.json`, four other personas each)
guard against tuning to the benchmark: pass one with `--dataset`. A new configuration replaces the
active one only when it is an improvement over every stored configuration on the selection benchmark
and does not regress on the current acceptance holdout by more than the tolerance; a holdout never
chooses between candidates. A holdout says something only the first time it is looked at, so
`evaluation/holdout-uses.json` records what each one was used for. All three are used: the next
search adds `holdout-v4` (at least 40 judged candidates per developer) and uses it once, for the
configuration it chose:

```bash
npm run manage -- evaluate_ranking --dataset evaluation/holdout-v4.json --config <active> --config <new> --record-holdout
```

Commit the changed record. Without the option an unused holdout is not evaluated; for another
configuration a used one is refused.

Configurations can opt into these scoring options (no stored configuration uses them yet):
`params.issues.difficulty_fit_mode: "weighted"` (difficulty fit grows with the number and quality
of fitting issues instead of one fitting issue scoring 1.0) and `params.relevance_scaling: true`
(activity, openness and the issue signals count in proportion to how relevant the project is),
plus their own minimum score: `params.min_score` with `params.min_score_basis` `"score"` (the
whole score) or `"relevance"` (the skill, language, framework and interest part only). Without
them, `RECOMMENDATION_MIN_SCORE` applies. `evaluate_ranking --min-score` overrides every
configuration's minimum and says so in the output.

`evaluation/baselines.json` records the stored configurations' metrics per dataset (with the
top N they were computed at), and a test fails when they move. After an intended ranking change,
run `npm run manage -- evaluate_ranking --write-baseline` and commit the file with the change.
Without `--dataset` it rewrites `benchmark-v1`, `personas-v2`, every other recorded dataset whose file exists,
and the selection benchmark. It merges: `--config v2-deterministic` replaces v2's entries and
keeps v1's. A different `--top-n` must cover every configuration recorded for the dataset, and
`--min-score` is refused (the test recomputes each configuration at its own minimum score).

The public sample page (`/sample`) shows an invented benchmark developer with matches ranked by a
named configuration. After activating another one, or after changing reason texts, set
`CONFIG_VERSION` in `services/evaluation/sample.py` if needed, run
`npm run manage -- export_sample` and commit `sample.json`; a backend test fails while it is out of
date.

To make a configuration active, use the activation command. It is the only way: the Django admin
shows the command on each configuration's page but never runs the benchmark comparison itself.

```bash
npm run manage -- activate_scoring_config v3-example
npm run manage -- activate_scoring_config v1-deterministic --force --reason "rollback after incident"
```

It refuses an unknown or invalid configuration, and one that is not an improvement over the
active one on the selection benchmark (it prints the failed metrics) or has no passed holdout use
recorded against the active one. `--force --reason` makes a
deliberate exception, such as a rollback; it also works when the benchmark or the active
configuration is unusable (audited as not compared). The verdict uses the pinned baseline
minimum score and top N, so a local `.env` cannot change it. If another activation lands while
one is being judged, it fails: run it again. Every activation is audited with both versions,
whether the rule was overridden, the reason and the failed metrics. It reads the record of holdout
uses, never a holdout. Recommendations regenerate under the new configuration on the next
freshness run.

To add a configuration, seed it inactive and activate it with the command; a seed never makes a
configuration active (only the `v1-deterministic` and `v2-deterministic` seeds did, and a test
fails if another one does):

1. Add a data migration in `apps/backend/recommendations/migrations/` with frozen copies of the
   weights, parameters and description (never import them from `services/`). Its forward step
   calls `_seeding.store_inactive(apps, version=..., description=..., weights=..., params=...)`
   and its reverse step `_seeding.remove_unused(apps, version=...)` (import the module with
   `from . import _seeding`). Re-applying it never changes a stored version, and reversing it
   deletes the version only while it is inactive and produced no recommendations.
2. Evaluate it against the active configuration (`evaluate_ranking --config <active> --config
   <new>`) and once on a fresh acceptance holdout (`--record-holdout`), then record its baseline
   (`--write-baseline`).
3. Activate it with `activate_scoring_config <new>`.

### GitHub usage report

```bash
npm run manage -- github_usage_report --since 30
```

Shows what finished syncs, discovery runs and keyword searches cost in GitHub requests: median, 90th
percentile and maximum per job, the share of conditional requests answered as unchanged (for the
user's own response cache and the shared one), repeated and rate-limited requests, and the lowest
remaining quota GitHub reported. Other tools of the same user share that quota. Jobs from before
usage was recorded are only counted, and the background refresh is not included. `--json OUT` writes
it (`--json ../../reports/github-usage.json`). Aggregates only; it changes nothing.

### Pull request language report

```bash
npm run manage -- pull_request_language_report --login <account> --login <account>
```

Measures whether the languages a merged pull request counts for are the ones it touched. It reads the
public merged pull requests of the accounts you name (`--limit`, 100 each) with the token in
`GITHUB_TOKEN`, about one request per pull request, and prints totals only: no account, repository or
file name. It changes no profile. Since 0.12.85 a pull request counts only for languages it touched;
the report shows how much that rule removes. `--json OUT` writes the totals.

### Discovery yield report

```bash
npm run manage -- discovery_report --since 30
```

Shows how discovery's search budget was spent, from finished discovery runs: per strategy
(language, skill, interest, topic search), per star band, per strategy and band and per star ceiling
(full or lowered; runs from before 0.12.86 count as full), the
requests (and how many GitHub refused), the results, the rejections per reason (`no_license`,
`archived`, …), the candidates recorded, results per request and the share of results recorded.
Use it before changing queries, shares, bands or the budget: such a change alters what users
are recommended. Runs from before 0.12.25 recorded no per-query yield and are only counted. A
repository found by two queries counts for both. `--json OUT` writes it (put it in the gitignored
`reports/`: `--json ../../reports/discovery.json`). Aggregates only: no user, job, repository or
query text; it changes nothing.

### Judging real developers

The personas were invented and judged by the same author who designed the ranking, so the
benchmark also takes real developers judged by a person who knows them. Export only accounts whose
owner agreed. Exports and sheets go in the repository's `judging/` folder, which is gitignored
(they are anonymized, but they describe a real person's skills). `npm run manage` runs in
`apps/backend`, so relative paths start there: `../../judging` below is that folder (created if
missing).

1. **Bigger pool.** The local `.env` caps discovery at 10 candidates. For the export, set
   `DISCOVERY_MAX_POOL=40` and `DISCOVERY_MAX_ANALYSES_PER_RUN=40`, run `npm start`, sign in as the
   developer and press **Refresh**; wait until the stage line shows recommendations are done. This
   uses that account's GitHub API budget.
2. **Export** (no GitHub calls; no username, email, GitHub id or token; neutral id):
   ```bash
   npm run manage -- export_benchmark_developer --user-id 2 --as real-a --out ../../judging/real-a.json
   ```
3. **Judge blind.** Write a sheet and grade it in a spreadsheet (2 highly relevant, 1 relevant,
   0 not relevant, blank = not judged; try to grade every row), or row by row in the terminal with
   `judge_sheet` (below). The command never overwrites an existing sheet. The sheet shows each repository's
   description, languages, topics, contribution files, activity and open issue count, in
   alphabetical order, and nothing the ranking computed:
   ```bash
   npm run manage -- benchmark_sheet --export ../../judging/real-a.json --out ../../judging/real-a.csv
   ```
4. **Import** the grades (validated; nothing is written on an error). `#` guide lines count only
   above the header; fully blank rows are ignored; a repeated repository or a grade without a
   repository fails naming the row:
   ```bash
   npm run manage -- import_judgments --export ../../judging/real-a.json --sheet ../../judging/real-a.csv
   ```
5. **Build** `benchmark-v2` from the personas and the judged exports (add `--on-conflict first`
   if two exports describe the same repository differently, e.g. exported on different days):
   ```bash
   npm run manage -- build_benchmark --name benchmark-v2 --out evaluation/benchmark-v2.json \
     --input evaluation/personas-v2.json --input ../../judging/real-a.json
   ```

#### Judging in the terminal

```bash
npm run manage -- judge_sheet --sheet ../../judging/real-a.csv
```

Works for every sheet on this page. It shows one ungraded row at a time, in a random order that stays
the same: type 0, 1 or 2, Enter for later, `b` for the row before, `q` to stop. Each grade is saved at
once, so stop whenever you like and run it again. Close the sheet in other programs first. Anybody who
runs the app can judge their own list this way and send only the printed results.

#### Judging issues

The benchmark judges projects, not issues. After a change of the rules that choose issues, compare
both choices blind, **before** the next refresh or generation runs with the new code (stop
`npm start`; only the stored recommendations still hold the old choice). Run
`npm run manage -- migrate` first: it adds columns the command reads and keeps the stored choice.

```bash
npm run manage -- issue_sheet --user-id 2 --sheet ../../judging/issues.csv --key ../../judging/issues-key.json
# grade the sheet without opening the key, then:
npm run manage -- issue_sheet --grades --sheet ../../judging/issues.csv --key ../../judging/issues-key.json
```

The command never overwrites an existing sheet or key: choose new names for another comparison.
The sheet holds only issues that one of the two choices has. Projects where an issue was closed,
locked, assigned, became too old or was analyzed again since the list was made are left out and
counted, because there the difference is not the rules'. The result is the mean grade of the old and
the new choice, the difference with its 95% interval, and "better", "worse" or "cannot be told"; with
fewer than 10 grades on a side it is always the last. It reads stored data only and asks GitHub for
nothing.

#### Judging projects from discovery

Compares two ways in which a discovery finds projects, up to 20 (`--rows`) from each side; projects
both sides find are left out. The pool and the stored projects do not change.

```bash
npm run manage -- project_sheet --compare stored --user-id 2 --sheet ../../judging/stored.csv --key ../../judging/stored-key.json
# grade the sheet without opening the key, then:
npm run manage -- project_sheet --compare stored --grades --sheet ../../judging/stored.csv --key ../../judging/stored-key.json
```

`stored` compares what searches found with the stored projects a discovery would add, from stored data
only. `ceilings` compares the full star ceilings with the lowered ones; it searches GitHub with that
user's access and writes nothing when a search fails or is incomplete. The result is the share of
relevant projects per side, the same kind of answer as above, and whether the new side is at most 10
percentage points lower, the rule both changes set for themselves.

#### After building

Once `benchmark-v2.json` holds a judged real developer, it is the **selection benchmark**:
`evaluate_ranking` uses it by default and reports the persona and real developers' means
separately. The file is gitignored, because skills and projects can point to a person even without a
name: keep your own copy. Only its results are committed, in `baselines.json`; the baseline test skips
a missing file. Once results are recorded, evaluating without `--dataset` and activating stop with an
error while the file is missing or damaged, instead of judging on the personas without a word.

## Your data

The account page (`/app/account`, linked in the header) holds these controls and "Sign out other
devices"; the public `/privacy` page lists what is stored.
**Delete GitHub data** removes everything derived from GitHub (profile, skills, recommendations,
your last keyword search, saved and hidden projects, feedback, job history) and keeps your
account, so you can sync again.
**Disconnect GitHub** deletes the stored credential and the same data at once, and revokes
ContribFinder's authorization on GitHub in the background (a worker job, retried if GitHub is
unreachable; the request never waits for GitHub). **Delete account** does both and removes the
account. None of these touch your GitHub account itself. Expired sign-in sessions are removed
daily.

## 2b. Run with Docker

```bash
cp .env.example .env    # or reuse the .env from `npm run setup`
docker compose up --build
```

Compose runs its own Postgres (host port 5433) and Redis, and overrides `DATABASE_URL` and
`REDIS_URL` with container hostnames, so the same `.env` works for both modes. If you copied
`.env.example`, fill in `DJANGO_SECRET_KEY` and `TOKEN_ENCRYPTION_KEYS` yourself (commands
are in the file).

The backend (http://127.0.0.1:8000) and the frontend (http://localhost:5173) are published on
the loopback interface only. Redis is not published on the host, so it never collides with the
WSL Redis that `npm start` uses, and Postgres stays on host port 5433. `DJANGO_SETTINGS_MODULE`
comes from `.env`, not from your shell. Vite polls for file changes in the container (bind
mounts from Windows send no file events). The frontend's `node_modules` live in an anonymous
volume, so after a frontend dependency change rebuild with
`docker compose up --build --renew-anon-volumes`.

## Deploying behind a proxy

Production settings (`config.settings.production`) refuse to start the web server, Celery
worker or beat when a system check reports an error (for example empty `TOKEN_ENCRYPTION_KEYS`),
and while the database lacks a migration of the new version. Nothing migrates by itself: run
`python manage.py migrate` before you start a new version. A database that is ahead does not block
the start, so the previous version can be started again.

Production also refuses values that only suit local development: a `DJANGO_SECRET_KEY` shorter than
50 characters, missing GitHub credentials, and a `FRONTEND_URL` or `GITHUB_OAUTH_REDIRECT_URI` that
does not start with `https://` or names the own machine. In every mode, only the GitHub scopes
`read:user` and `user:email` can be configured, and changing a period that the privacy page states
gives a warning.

One image runs all three processes (`docker build --tag contribfinder-backend apps/backend`):

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3   # web server, the default command
celery -A config worker --loglevel=info
celery -A config beat --loglevel=info --schedule /tmp/celerybeat-schedule   # exactly one
```

Route `/api/`, `/admin/` and `/static/` to the web server; `/static/` holds the admin's styles and
scripts, which are collected when the image is built.

An encrypted Redis needs an address that ends with `?ssl_cert_reqs=required`
(`rediss://...:6380/0?ssl_cert_reqs=required`), so that the server's certificate is checked; add
`&ssl_ca_certs=<file>` for an own certificate authority. Queue and cache share one Redis: set its
`maxmemory-policy` to `volatile-lru`, so that a full Redis drops cache entries and never waiting jobs.

Set `NUM_PROXIES` to the number of proxies you control in front of Django (usually 1 for a
TLS-terminating load balancer). With `0`, forwarded headers are ignored: every client behind the
proxy shares one throttle bucket and HTTPS detection fails, so the SSL redirect loops (system
check `core.W002` warns about this). `/api/v1/health/` is never throttled or redirected and
accepts any host name, so probes can use plain HTTP and the server's IP address. Route traffic by its status code: 503 means that the database is not
reachable. Without Redis the app still answers, so the code stays 200 and `status` is `degraded`.
Let monitoring read two fields: `status` (`ok` or `degraded`), and `background_work`, which says
whether the periodic tasks succeeded lately (`ok`, `late` when one missed three of its runs,
`unknown`, or `not_configured` without Redis). The worker's log names a late task. `background_work`
never changes `status` or the status code.

### Content Security Policy

Every Django response carries a `Content-Security-Policy` header: API responses (JSON) allow
loading nothing, and the admin and error pages allow resources from their own origin only
(`CONTENT_SECURITY_POLICY_API` and `CONTENT_SECURITY_POLICY_HTML` in
`config/settings/base.py`; system check `core.E060` refuses an empty one). The built SPA
(`npm run build`) declares its own policy in a `<meta>` tag in `dist/index.html`
(`apps/frontend/csp.config.ts`); the Vite dev server does not, because hot reload needs an
inline script. Whatever serves `dist/` in production should send the same policy as a
`Content-Security-Policy` header with `frame-ancestors 'none'` added, which a meta tag cannot
set.

## Secrets

`TOKEN_ENCRYPTION_KEYS` encrypts stored GitHub tokens (access and refresh tokens). To rotate:

1. Put a new key first (`new,old`) and restart the backend and the worker. Old tokens still
   decrypt.
2. Run `npm run manage -- rotate_token_encryption`. It encrypts every stored token with the new key
   and prints how many it could not read.
3. Wait a day, so that queued revocations (which hold encrypted tokens too) are done, then remove
   the old key.

If every key is lost, users just sign in again. Never commit `.env`. Report vulnerabilities privately ([`SECURITY.md`](SECURITY.md)).

## Tests

`uv run pytest` in `apps/backend` (uses local PostgreSQL) and `npm test` in `apps/frontend`.
Of your `.env`, pytest uses only `DATABASE_URL` (`DJANGO_READ_DOTENV=DATABASE_URL` in the test
settings), so local results match CI's; an explicit environment variable still wins.
`npm run test:scripts` at the root tests the dev runners (process matching, port waits, beat
schedule name, version check) with Node's built-in test runner; CI runs them on Linux and on
Windows (`scripts-windows`). CI installs exactly what the lockfiles record (`uv sync --locked`,
`npm ci`): a `pyproject.toml` change without `uv lock` fails it. The OpenAPI type generator
(`npm run api:sync`) has its own locked npm tree in `apps/frontend/tools/api-types`
(TypeScript 5; the app is on 6), installed by `npm run setup`.
`tests/test_migration_round_trip.py` unapplies every app's migrations and applies them again
(about 18 s): give every `RunPython` / `RunSQL` a reverse (`noop` when there is nothing to undo),
or it fails naming the migration.
All commands are in `CLAUDE.md` §6.

### GitHub API check

`npm run manage -- check_github_api` reads a few public repositories through the real GitHub client
and fails when a value the app relies on is missing or GitHub no longer supports our API version. It
needs a token in `GITHUB_TOKEN` and runs weekly in CI (`.github/workflows/github-api.yml`), never on
pull requests. Exit codes: 0 fine, 1 a difference, 2 could not check.

### Dependency audit

`npm run audit:deps` at the root checks every lockfile for known vulnerabilities: the backend's
`uv.lock` with `pip-audit` (run through `uv`, nothing installed into the project) and every npm
lockfile (root, `apps/frontend`, and the API type generator's `apps/frontend/tools/api-types`;
`NPM_TREES` in `scripts/env.mjs`) with `npm audit`. It reads only the locked versions. Any Python
advisory and any high or critical npm advisory fails it (exit 1); low and moderate npm advisories
are listed only, and a Python package pip-audit could not check fails too. Every locked
package is audited on every platform (environment markers are ignored). Exit 2 means an audit
could not run. CI runs it on every pull request and push
to `main`, every Monday and on demand (`.github/workflows/audit.yml`), so a new advisory turns
it red without a commit.

Fix a finding by upgrading (`uv lock --upgrade-package NAME` in `apps/backend`;
`npm audit fix --package-lock-only` in the folder named), then run the tests. If your npm config
has `allow-remote=none`, the frontend needs `--allow-remote=all` for that one command (a
Tailwind WebAssembly package is fetched by URL). When no fixed version exists yet, accept the
advisory in `audit-accepted.json`:

```json
[
  {
    "ecosystem": "npm",
    "id": "GHSA-xxxx-xxxx-xxxx",
    "package": "example",
    "reason": "Build-time only; no fixed version yet.",
    "accepted_on": "2026-10-28"
  }
]
```

`ecosystem` is `pypi` or `npm`; `id` is the advisory id the audit prints (a PyPI alias works
too). Every field is required and unknown fields are refused. The audit lists entries that no
longer match anything: remove them.

### End-to-end tests

Playwright runs the main flows (first sign-in to the first recommendations, onboarding, dashboard,
save, dismiss and undo, relevant issues, logging out, disconnecting, data and account deletion) in
Chromium against the real backend and PostgreSQL. Nothing calls GitHub: a stand-in on port 8002
(`scripts/e2e-github.mjs`) answers for it, and most tests use sessions created by a seed command
that only `config.settings.e2e` installs.

- One-time: `npx playwright install chromium` in `apps/frontend`. The `contribfinder` role
  needs `CREATEDB`, as for `pytest`: the seed creates the `contribfinder_e2e` database.
- `npm run e2e` in `apps/frontend`. It re-seeds the database on every run, starts Django on
  `127.0.0.1:8001`, builds the SPA into `dist-e2e/` (gitignored; your `dist/` is left alone) and
  serves that build with `vite preview` on `5174`, so it runs alongside `npm start`. The tests
  see what ships, Content Security Policy included.
- A test fails on any problem a page reports: an uncaught error, an error in the console (policy
  violations too), an error answer other than 401, a file that does not load. A test that causes one
  on purpose takes it with `pageProblems.take()` (`e2e/fixtures.ts`).
- Every page is opened wide and phone-sized, light and dark, and checked for width, one main heading
  and accessibility (axe). A new route goes in `e2e/pages.ts`; `npm test` fails until it does.
- When the app asks GitHub for something new, add the answer to `scripts/e2e-github.mjs`. The test of
  the first sign-in names an address the stand-in does not know.
- `E2E_DEV_SERVER=1 npm run e2e` uses the Vite dev server instead (no build, no policy): quicker
  while writing a spec. CI never sets it.
- Retries are set by `RETRIES` in `playwright.config.ts` (the seed builds one copy of each
  data-changing user per attempt). CLI `--retries` and `--repeat-each` are not supported for
  those tests: they fail at sign-in saying so. A second run inside one `--ui` session is not
  supported either and cannot be detected: those tests fail on data the first run changed.
  Run `npm run e2e` (or restart `--ui`) again for a fresh seed.
- Of your `.env` only `DATABASE_URL` is used (`DJANGO_READ_DOTENV=0` for Django), so local runs
  see the same settings as CI. The SPA build does read `apps/frontend/.env*` files (Vite), so
  keep `VITE_*` overrides out of them when comparing with CI, which has none.

## Known limitations

- **No semantic matching yet.** Ranking is deterministic, from skills, languages, topics and
  activity; embeddings come later (Phase 6).
- **Docs-style repositories** with a code language and no list topic (for example
  `system-design-primer`) can pass the "not code" filter (K-4).
- **Issue recommendations are not benchmarked**; only repository ranking is measured (K-3).
- **Two discovery changes of 0.12.86 are not judged yet** (lower star ceilings, stored projects as
  candidates): whether their finds are as relevant is open (K-8; "Judging projects from discovery").
- **The issue rules of 0.12.87 are not judged yet** (technologies, "beginner", not ready to start):
  whether they choose better issues is open (K-9; "Judging issues").
- **Public data only:** private repositories and private contributions are never read.

Verified findings and their fix batches: [`Bug_Backlog.md`](Bug_Backlog.md). Release notes:
[`CHANGELOG.md`](CHANGELOG.md).

## Versioning

`VERSION` is the single source of truth. Keep `package.json`, `apps/frontend/package.json` and
`apps/backend/pyproject.toml` in sync; `npm run check:version` (also run in CI) verifies it.
Before the MVP, each completed roadmap phase bumps the minor version; fix releases bump the patch
version.

## Context

`read_manifests(client, full_name, entries=None)` is shared by the sync and by candidate analysis,
which passes the root listing it also needs for the setup facts. Checked against GitHub on 2026-12-26:
`GET /repos/{r}/git/trees/HEAD?recursive=1` works without knowing the branch, and gives path, mode,
type and size. `pallets/flask` has 287 entries (66 KB), `django/django` 10,385 (2.5 MB). GitHub cuts at
100,000 entries or 7 MB and says so with `truncated`.

## Goals / Non-Goals

**Goals:** find the dependencies of a monorepo; keep requests bounded.

**Non-Goals:** workspace files, lock files, new manifest formats, per-folder languages.

## Decisions

**D1. The tree request replaces the root listing** in the sync only. Entries that are not regular files
(symlinks by mode, submodules) are dropped. An empty repository answers 409 and has no files.

**D2. A pure function chooses the paths:** supported file name, no excluded folder anywhere in the
path, path at most 255 characters, size within `GITHUB_MANIFEST_MAX_BYTES`. Sorted by depth, then by
path, cut at `GITHUB_MANIFEST_MAX_FILES` (default 8). Root files have depth 0, so nothing read today
is lost unless a root holds more than 8 manifests, which the 8 supported names cannot exceed.

**D3. Excluded folders are a setting,** `GITHUB_MANIFEST_EXCLUDED_DIRS`, compared without case:
`node_modules`, `vendor`, `third_party`, `examples`, `example`, `samples`, `sample`, `demo`, `demos`,
`test`, `tests`, `testdata`, `fixtures`, `docs`, `doc`, `templates`, `dist`, `build`, and every folder that
starts with a dot. Flask and Django show why: their nested manifests are examples, docs and a test
template. A false skill from a tutorial copy is worse than a missed one.

**D4. The same package in two files keeps the shallowest path,** because the first one wins today.

**D5. Fall back to the root listing** when the tree is truncated, over the response size limit or
not found. Rate limits, transient errors and a rejected token propagate.

**D6. Candidates stay on root files.** Including them would add files to each of up to 60 analyses per
run and change every match. It can follow once the effect on profiles is known.

## Risks / Trade-offs

- [A repository that is somebody's own and also a candidate for another user has one dependency
  list, written by both] → The last writer wins, as today; with this change the lists can differ. The
  owner's profile keeps its evidence until the next analysis, and the next sync restores the list.
  Rare, and never wrong data: both lists are true.
- [One repository with many services gives many skills] → Each is a real dependency. Repeated
  evidence for one skill counts once per repository already.
- [Coursework in subfolders appears] → `choose-profile-repositories` lets the user leave a
  repository out.
- [A copied package in a folder no exclusion names counts as the user's] → Accepted: seen once (a
  jQuery plugin in an old project). The user can leave that repository out. If it turns up more
  often, skip a `package.json` whose `repository` names another GitHub project.

**D7. Unchanged repositories are not read again.** `Repository.manifests_read_at` is the time a sync
read the whole repository. While the last push is older, and the read is younger than the
dependencies age in `REPO_STALE_AFTER` (7 days), the step asks nothing. That age bounds what a push
time does not show: a new parser, new settings, another default branch, a clock difference with
GitHub. The one function that stores dependencies also sets the time, so the root-only read of a
candidate analysis clears it.

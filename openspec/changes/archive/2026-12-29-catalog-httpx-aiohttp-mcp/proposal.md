## Why

The skill catalog misses three technologies that are common among the stored projects: HTTPX (a dependency of 44), aiohttp (22) and the Model Context Protocol (topic of 106, dependency of 31). A project built on them looks like a plain Python or TypeScript project, so it matches people who have never used them just as well as people who have.

## What Changes

- The catalog gets HTTPX and aiohttp (libraries) and the Model Context Protocol (tool), each with its topics, packages and README names.
- The taxonomy version changes.
- **Changes what users are recommended**, slightly: a project using them scores lower for a user who has not shown them, and higher for one who has.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `skill-detection`: the technologies the catalog must cover.

## Impact

- Backend: `services/profiling/taxonomy.py` and its tests.
- Stored profiles change at their next analysis: run `reanalyze_profiles` once.
- No API change, no migration, no GitHub request.

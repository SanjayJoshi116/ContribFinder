## Why

ContribFinder has analyzed far more projects than one pool holds, and never looks at them again. Run on the 207 eligible stored projects within the star limits, the ranking puts only 14 projects of the pool among its first 40; 77 projects outside the pool would get the label "Strong". They match by their dependencies, which GitHub's search cannot do.

## What Changes

- After its searches, a discovery ranks the stored projects for the developer and adds the best of them, 10 at most, to the candidates.
- They carry their own source, `stored_match`.
- **Changes what users are recommended.** The scoring stays the same.

Not included: showing the source to the user; finding similar projects to a given one.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-discovery`: the additional source and its limits.

## Impact

- Backend: `services/discovery/service.py`, a new member of `DiscoverySource` (one migration for the choices), one setting with a system check and `.env.example`.
- API: a new value of the candidate source (additive); generated types.
- GitHub: no search; up to 10 projects per run may need an analysis (about 12 requests each), within the existing cap.
- Order: after `spread-star-ranges`, because most stored projects come from the same top edge (3 of 207 have under 700 stars).

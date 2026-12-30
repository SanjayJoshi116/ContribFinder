## Why

GitHub answers the discovery searches with the most starred projects first, because the queries hold no text to compare. So nearly all finds sit at the top edge of a star band: the median in the measured pool is 972 stars in the band 20 to 999 and 9,850 in the band 1,000 to 9,999. Suitable smaller projects are never seen.

## What Changes

- Every second search of a run uses a lower ceiling inside its star band, for example 20 to 271 instead of 20 to 999. The number of searches stays the same.
- The discovery report shows the yield of both kinds.
- **Changes what users are recommended.** The scoring stays the same.

Not included: asking only for projects with "good first issue" issues. Tried on 2026-12-29: narrow topics then have 1 to 9 results instead of 30.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-discovery`: the star ceilings of the planned searches and the yield report.

## Impact

- Backend: `services/discovery/{queries,service,yield_report}.py`. No migration, no API change, no new setting.
- GitHub: the same number of searches.
- The benchmark starts from a fixed pool and cannot judge this. A small blind comparison by the owner decides (tasks 2).

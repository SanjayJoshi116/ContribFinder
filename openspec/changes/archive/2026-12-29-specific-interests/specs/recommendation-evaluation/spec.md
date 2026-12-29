## MODIFIED Requirements

### Requirement: Holdout benchmark
The repository SHALL include a holdout dataset `holdout-v1`, in the benchmark format, with at least four benchmark developers whose profiles differ from those in `benchmark-v1` (including at least one beginner and one developer whose strongest match is a quiet, low-activity repository). Its judgments SHALL be written before any candidate configuration of the change that introduces it is evaluated. The holdout SHALL only be used to accept or reject a configuration already chosen on `benchmark-v1`, never to choose between candidates. A holdout whose results for a change's candidates were recorded SHALL NOT be the acceptance set of a later change; that change SHALL add a fresh holdout, judged before any of its candidates is evaluated. `holdout-v1` was used this way by `ranking-v3-deterministic`, `holdout-v2` by `ranking-min-score-config` and `holdout-v3` by `specific-interests`; the next change that evaluates candidates SHALL add `holdout-v4`. It SHALL contain no real GitHub user data.

#### Scenario: Used holdout
- **WHEN** a change evaluates candidates after `holdout-v1`, `holdout-v2` and `holdout-v3` results for earlier candidates were recorded
- **THEN** it adds `holdout-v4` and accepts or rejects its chosen candidate on it, not on an earlier holdout

#### Scenario: Fresh holdout loads
- **WHEN** `holdout-v3` is loaded
- **THEN** it validates, with at least four developers, none sharing an identifier with `benchmark-v1`, `holdout-v1` or `holdout-v2`

#### Scenario: Holdout loads
- **WHEN** `holdout-v1` is loaded
- **THEN** it validates, with at least four developers, none sharing an identifier with `benchmark-v1`

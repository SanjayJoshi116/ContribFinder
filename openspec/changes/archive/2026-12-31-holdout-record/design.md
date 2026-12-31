## Context

`holdout-v1` to `holdout-v3` were used by the changes `ranking-v3-deterministic`, `ranking-min-score-config` and `specific-interests`; none of their configurations was stored. The spec allows a new configuration only when no metric on the current holdout is lower than the active one's by more than the tolerance. Stored configurations never change.

## Goals / Non-Goals

**Goals:** a holdout counts once; activation knows whether it was passed.

**Non-Goals:** preventing a determined person from reading a holdout; a diary of all ranking decisions (designs, the backlog and `CLAUDE_HISTORY.md` hold them).

## Decisions

**D1. One committed JSON list**, `evaluation/holdout-uses.json`. An entry: dataset, change or configuration version, a hash of its weights and params, the version compared with, date, tolerance, metrics of both, passed or not. The three old uses are entered with the name of their change and without figures.

**D2. Writing is explicit:** `evaluate_ranking --dataset .../holdout-v4.json --config <active> --config <new> --record-holdout`. It takes exactly two stored configurations and the pinned minimum score and top N, as the baseline does. The record is written before the result is printed, so nobody looks first and decides later.

**D3. Without the option a holdout is refused**, unless it is already used up. Looking at an old one for its data stays possible, with a line that says what it was used for.

**D4. One configuration per holdout.** The same pair may run again and changes nothing. Another configuration is refused with the hint to add the next holdout.

**D5. Activation looks for a passed entry** with the version, the same hash and the currently active version as the one compared with. The benchmark check stays. A missing or failed entry is one more reason in the list of failures, so `--force --reason` works as today.

**D6. The hash** is taken over sorted JSON of weights and params. It guards against a configuration of the same name in another database.

## Risks / Trade-offs

- [Rollback to an old configuration] → Needs `--force` already today, because it does not win on the benchmark.
- [The active version changed after the holdout was used] → The entry no longer fits and a new holdout is needed. Right: the comparison was with something else.

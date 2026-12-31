## Context

`selection_dataset()` returns `benchmark-v2` when it can be read and holds a real developer, and `benchmark-v1` otherwise, also after an `OSError` or invalid JSON. `load` would report such a file. The baseline test skips recorded datasets whose file is missing, so CI passes without it. `check_source` requires recorded datasets in the evaluation folder.

## Goals / Non-Goals

**Goals:** publishing takes a deliberate act; the benchmark never changes without a word.

**Non-Goals:** encrypting the file, sharing it between machines, removing anything from history (nothing was committed).

## Decisions

**D1. The file stays where it is, ignored by git.** Another folder would need a second rule for `check_source` and the baseline test. Somebody who has the consent of everyone in the file can still use `git add -f`.

**D2. No checksum.** `baselines.json` holds the results of every stored configuration on the file. A changed file gives other results and the baseline test fails on the machine that has it, which is what a checksum would say.

**D3. The recorded results tell that the file should exist.** `selection_dataset` reads the names in `baselines.json`. With `benchmark-v2` recorded and no file, it raises `DatasetError` with the name and the way out: copy the file, or name a dataset. A file that exists but cannot be read is an error too, recorded or not. A readable file without a real developer means the personas, as today.

**D4. Activation needs no change:** an unusable benchmark already refuses an unforced activation, and a forced one is recorded as not compared.

## Risks / Trade-offs

- [CI cannot recompute the results for real developers] → Accepted. The personas stay in CI.
- [A deployed server has no `benchmark-v2`] → Activation there needs `--force` with a reason. Judge on the machine that has the file.

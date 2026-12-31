## 1. Learning goals in the data

- [x] 1.1 Add the optional field to the parser and the export, and the pinned strength with `--goal-confidence` to the evaluation (D5, D6); tests: unknown skill, no field, override, the recorded results of `benchmark-v1` unchanged

## 2. Data

- [x] 2.1 Write the catalog (D3) and the eight developers (D2) without grades; test the counts of the requirement
- [x] 2.2 Write all grades from a blind sheet before any evaluation (D4) and note that in the file's description

## 3. Selection benchmark

- [x] 3.1 Use `personas-v2` where no real developer is judged; keep `benchmark-v1` in the baseline and name it in `sample.py` (D8); adapt the tests
- [ ] 3.2 Write the baseline for both stored configurations and note the simple orders and the accepted random changes in `design.md`

## 4. Checks and release

- [x] 4.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 4.2 README "Evaluating a ranking change" and "Judging real developers", CLAUDE.md §4, §6 and §7; release housekeeping (CLAUDE.md §8); move the ideas to "Shipped" in `ideas.md` (also "Benchmark projects like real ones" of the module `matching`)
- [x] 4.3 Ask the owner about the improvement rule with the new figures (idea "An improvement rule that fits the size"): it stays (D10)

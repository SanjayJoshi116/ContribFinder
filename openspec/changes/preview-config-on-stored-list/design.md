## Context

A generation is `load_developer`, `load_candidates` and `rank_stored(dev, candidates, config, now)`, followed by the cut to `RECOMMENDATIONS_TOP_N`. Nothing is written before `_persist`. `Scored.parts` holds what each signal adds to the score. `evaluate_ranking` reads stored versions and configuration files through `stored_config` and `file_config`, with full validation.

## Goals / Non-Goals

**Goals:** the two lists a generation would store now, compared.

**Non-Goals:** a verdict or a gate for activation, several users at once, a preview in the app.

## Decisions

**D1. Same functions as the generation.** Both lists come from one load of the profile and the candidates and one reference time, so every difference comes from the configurations. A `ConfigSpec` from a file becomes an unsaved `ScoringConfig`, which is what `rank_stored` takes.

**D2. The comparison is a pure function** on the two ranked lists and the cut: entering, leaving, label changes, and moves by at least five places. It is tested without a database.

**D3. The signal named for a project is the one whose contribution differs most** between the two configurations. A place also depends on the other projects, so the text says "largest change: framework +0.08", not "because of". A project whose own contributions are equal is shown as moved by others.

**D4. Arguments:** `--user-id`, then `--config` or `--config-file` for the new one and `--against` for the other, by default the active one. `--json OUT` writes everything through `core.reports.write_json`.

**D5. Only stored rows are read.** The output names projects of one user's list, so the file belongs in the gitignored `reports/`, like the other reports. It holds no login and no profile data.

## Risks / Trade-offs

- [One list invites tuning weights to it] → The output ends with the sentence that only `evaluate_ranking` decides.
- [A refresh writes while the command runs] → The two rankings load the issues separately and could differ in one of them. The command says so when a job of the user is active.

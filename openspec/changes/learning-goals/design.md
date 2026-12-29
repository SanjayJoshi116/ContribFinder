## Context

A project in a language the user does not know has skill, language and framework signals of 0 and usually misses the minimum score. So searching for a goal is not enough; the ranking has to know it.

Measured 2026-12-29 in memory on `benchmark-v1`: one persona's own candidates plus those of another persona, whose language is set as the goal. The number of the other persona's projects that are ranked, out of 8 to 11:

| Persona, goal | no goal | 0.30 | 0.40 | 0.50 | 0.60 |
|---|---|---|---|---|---|
| Django, wants Rust | 3 | 7 | 7 | 7 | 7 |
| Frontend, wants Rust | 3 | 8 | 8 | 8 | 8 |
| Rust, wants Python and Django | 0 | 8 | 8 | 8 | 8 |

At 0.40 the first of them is at place 7 to 10 of 17 to 19, behind the projects that fit what the user knows. The benchmark has no goals and no judgments for them, so it can only prove that nothing changes without one.

## Goals / Non-Goals

**Goals:** a stated wish finds projects without mixing it with evidence.

**Non-Goals:**
- Stated skills ("I know Rust"): the profile stays based on evidence.
- Preferred project size and issue difficulty: separate idea.
- Suggesting goals from the README.
- Preferring beginner issues in the goal's language: the experience level is about the user as a whole.

## Decisions

1. **Stored as a list of skill slugs on `DeveloperProfile`** (`learning_goals`, at most 3). Survives analyses and is deleted by the existing cascade.
2. **The goal raises the confidence that matching reads, not the skill.** `DeveloperFeatures` gets the goals and their strength; the skill, language and framework signals read the higher of shown confidence and goal strength. Issue matching and the "in your profile" mark keep reading the shown confidence, because their texts say "technologies you use". Alternative: a signal of its own. Rejected: it needs a weight, so a new scoring configuration that changes the ranking for everybody.
3. **Evidence items carry `goal: true`** when the goal raised the value. The skill, language and framework texts name those items separately ("Shares Python with your profile; also uses Rust, which you want to learn"). No new reason type, so no migration and no change in the interface.
4. **Goals use the existing search strategies**, a language goal the language search and any other goal the skill search. In each strategy the order is: strongest own skill, first goal, next own skill, next goal. With the default budget (2 language and 4 skill queries) the strongest own language always stays. A strategy of its own would change the split of the budget and need a new source value.
5. **`LEARNING_GOAL_CONFIDENCE`, default 0.40, is a setting** like the evidence weights: it describes the developer side, not the scoring configuration. The value used is stored in the evidence of the reason.
6. **Saving starts a discovery, not an analysis**: no profile content depends on goals. The recommendations follow the discovery, also a failed one: they are then ranked from the stored projects. Without a connected GitHub account only the recommendations are generated again.
7. **`GET /api/v1/skills` lists the catalog** (170 entries, one page) for a native select grouped by category. A list built into the frontend would drift from the catalog.

## Risks / Trade-offs

- [Goal searches take places from the user's own skills] → At most every second one, and never the first.
- [The user expects beginner projects] → The form says that projects are matched to the goal, and issue difficulty is shown as always.
- [A benchmark cannot show that goals help] → It proves that nothing changes without a goal..
- [An exported benchmark developer has no goals] → `export_benchmark_developer` leaves them out and says so.

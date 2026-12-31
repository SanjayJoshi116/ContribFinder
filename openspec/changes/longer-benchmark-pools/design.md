## Context

Six developers have 66 places in their pools and 65 grades over a catalog of 40 projects. Tried in memory with the whole catalog for everybody, missing grades counted as 0: Recall@10 of a random order falls from 0.91 to 0.24 and its NDCG@10 from 0.69 to 0.18, while `v2-deterministic` falls only from 0.966 to 0.939. So the longer pools separate knowledge from chance. For the beginner 5 of the first 10 were ungraded, so the missing grades must be written, not assumed.

## Goals / Non-Goals

**Goals:** data on which a better ranking can be seen.

**Non-Goals:** another improvement rule (decide on the new data, with the owner); real developers; replacing old results; a change of the ranking.

## Decisions

**D1. A new file, not a new version of the old one.** `benchmark-v1` has recorded results and texts that quote them. The name `personas-v2` avoids `benchmark-v2`, which is reserved for real developers.

**D2. The six developers keep their profiles and descriptions.** Two are added: one with a goal in a language they have never used, one with a goal next to what they know. With 8 developers and the 40 projects that is 320 grades: 65 are taken over after a second look, because D3 changes the projects, and 255 are new. Most are an obvious 0.

**D3. The projects get the dependencies and topics such a project would have**, so that at least half of them have 6 to 13 known technologies. Descriptions stay.

**D4. Grades first.** They are written from the descriptions, with an alphabetical sheet and without running any configuration, and committed before the first evaluation. The figures above were seen before that; they concern lists of names with assumed zeros and must not be used for a grade. Grading 0 to 2 as before.

**D5. Goals are a list of skills per developer.** Their strength is not part of the data: evaluation uses a pinned 0.40, the default of `LEARNING_GOAL_CONFIDENCE`, and `--goal-confidence` replaces it for every configuration of a run. So the open question of `learning-goals` can be asked with three runs. The field is optional, the format stays 1, and old files give the same results.

**D6. The export writes the goals.** They are skills from the catalog, like the ones it already holds. Older exports are read as having none.

**D7. Search ranks are kept where they exist** and empty for the added projects. They only break ties.

**D8. The sample page keeps reading `benchmark-v1`** by name, so its content does not change.

**D9. The baseline test checks both files.** A run takes well under a second more.

**D10. The improvement rule stays, and `v2-deterministic` stays active (owner, 2026-12-31).** On `personas-v2` `v1-deterministic` has NDCG@10 0.8308 against 0.8200 and is higher on the other four metrics too. The 95% interval of the NDCG@10 difference is -0.010 to +0.031, so this is inconclusive; on `benchmark-v1` v2 leads by 0.020. An activation also needs a passed fresh holdout, which v1 does not have. The spec already asks a new configuration to improve on every stored one, so on v1 too, but `activate_scoring_config` compares with the active one only: whoever activates checks v1 with `evaluate_ranking`. The grades are not changed now that both rankings have been seen (D4).

## Risks / Trade-offs

- [One author invents developers, projects and grades, as before] → Better data of the same kind. Only real developers (K-1) change that.
- [8 developers are still few] → The improvement rule stays as strict and as easy as it is until it is decided on this data.
- [The active configuration may do badly on it] → Good to know. It stays active until another one wins.

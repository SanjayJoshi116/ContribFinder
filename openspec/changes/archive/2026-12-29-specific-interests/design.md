## Context

See proposal.md for the reasons. An interest is part of the profile when its strength reaches `INTEREST_MIN_STRENGTH` (0.35) or it has evidence from two repositories. The benchmark files store finished interests, so they can judge how an interest is used, not how it is detected.

Measured 2026-12-29, in memory, nothing stored, active configuration `v2-deterministic`:

| Dataset | NDCG@10 before | after "Open source" is ignored | Other metrics |
|---|---|---|---|
| `benchmark-v1` | 0.9654 | 0.9661 | unchanged |
| `holdout-v1` | 0.9342 | 0.9342 | unchanged |
| `holdout-v2` | 0.9745 | 0.9786 | Precision@5 0.70 to 0.75, rest unchanged |

In each file only the beginner persona has the interest, and what drops out of its list is an unrelated Unity project judged 0. The gain is small and rests on one persona per file.

Contribution weight on the real profile: at 0.40 "Databases" and "Scientific computing" stay, below the user's own subjects; at 0.30 they are gone. Together with the first part, the three interest searches become AI / machine learning, data engineering and web development.

## Goals / Non-Goals

**Goals:** interests that tell one developer from another decide searches and ranking.

**Non-Goals:**
- Removing "Open source" from the catalog: the benchmark files name it, and the user did say it.
- Changing the summary, which may still mention it.
- A list the operator can configure: one entry needs no setting.

## Decisions

1. **A flag on the catalog entry** (`InterestDef.matched: bool = True`, `False` for "Open source"). One place says it, and search and ranking read it. Alternative: drop the interest from the stored profile. Rejected: the page would no longer show evidence the user has.
2. **Applied where a repository's interests are read** (`repository_interests`), so the signal, its evidence and the reason follow. In the query planner such an interest gives no query, and its topics are also left out of topic search. Otherwise `open-source` on two own repositories would bring the search back.
3. **Contribution weight 0.30, no new rule.** The existing "minimum or two repositories" rule then asks for the second sign. It is also the weight a contributed project's topic has as skill evidence (`contributed-topic-evidence`). Alternative 0.40: keeps interests that rest on one project.

## Risks / Trade-offs

- [A user whose only public work is one contribution loses that interest] → Their skills still drive searches and matches. Two contributions bring it back.
- [The gain on the benchmark comes from one persona] → Both holdouts agree and nothing gets worse. They were already used, so a fresh `holdout-v3` decides, as the project rule asks.
- [The benchmark cannot judge the contribution weight] → Compare each stored profile and its planned searches before and after; the owner decides.
- [An installation that sets the contribution weight itself keeps its value] → Intended.

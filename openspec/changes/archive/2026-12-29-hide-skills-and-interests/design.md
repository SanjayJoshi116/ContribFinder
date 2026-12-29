## Context

Every analysis deletes and recreates the skill and interest rows, so a mark on them would be lost. The profile row itself stays, and analysis already leaves the preference fields on it alone. Searches, keyword search, matching and the summary all read the stored skills and interests.

## Goals / Non-Goals

**Goals:** one correction that every reader follows, without changing the readers.

**Non-Goals:**
- Adding skills that were not detected (`learning-goals`).
- Hiding a single piece of evidence.
- Learning from hidden entries, or telling the operator about them.

## Decisions

1. **Store the choice on `DeveloperProfile`** as two lists of catalog slugs. It survives analyses and is deleted with the GitHub data by the existing cascade. Alternative: a table of its own. Rejected: nothing queries it, and it would need its own deletion and privacy entry.
2. **The analysis leaves hidden entries out**, before confidence counts, experience level and summary. Every reader is then right without a change, and none can be forgotten. Alternative: keep the rows with a mark and filter in each reader. Rejected: at least four readers, and each new one could forget it.
3. **The complete set in one request**, as for repositories: `{"skills": [...], "interests": [...]}`. Stored under the job locks and then the profile lock, and followed by `analyze_new_choice`, which also covers running jobs.
4. **An unknown slug is refused; a stored slug that later leaves the catalog is ignored.**
5. **The page hides an entry at once** by filtering with the saved lists while the analysis runs. A failed save brings it back, with an error text at its place.
6. **The hide button sits in the opened entry**, below the evidence. The user sees why the skill is there before hiding it, and the list gets no extra column.

## Risks / Trade-offs

- [The evidence of a hidden entry is not visible] → It returns with the next analysis after "Show again".
- [Hiding a main language empties the recommendations] → The hidden list stays on the page with "Show again".
- [Each change starts an analysis and a discovery, which costs GitHub requests] → Quick changes join the running job, as today for repositories.

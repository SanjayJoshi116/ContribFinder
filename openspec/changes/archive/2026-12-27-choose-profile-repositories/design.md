## Context

Owner links survive a sync: the repositories step deletes links that are gone and creates missing
ones, without touching the others. `build_input` loads the owned repositories; discovery reads their
topics separately (`DiscoveryService._input`). A finished analysis starts a discovery run, which costs
hundreds of GitHub requests.

## Goals / Non-Goals

**Goals:** a choice that is easy to undo and costs one pipeline run per save.

**Non-Goals:** instant effect per click, hiding repositories from the list.

## Decisions

**D1. `UserRepository.counts_for_profile`, default true.** Deleted with the link, so data deletion and
the privacy test need nothing new. Forks never count; they get no check box.

**D2. One request replaces the whole choice:** `PUT /api/v1/profile/repositories/excluded` with
`{"repository_ids": [...]}`. One switch per repository would start an analysis and a discovery run per
click. The whole set makes the request safe to repeat, and two tabs end in one of the two choices.
Ids that are not the user's own repositories give 400 and change nothing. The answer is 200 with
the stored ids. An unchanged choice starts nothing.

**D3. Flags and the analysis job commit together** (`start_profile_analysis`, sent on commit). An
analysis that already runs may have read the old flags: it is asked to run again through the existing
`rerun_requested` flag, as recommendation generation does. The helper in `services/jobs.py` is
generalized for both. During a sync nothing extra is needed when its analysis has not started; when
it has, the separate analysis runs after, and the rule against older snapshots protects the result.

A sync that ends without its analysis would leave the choice unused, so the saved choice is noted on
the sync and its failure starts the separate analysis, also when its worker died or a new sync
replaces it. A user without a profile gets none: their
first analysis reads the choice.

**D4. Filter at the two readers:** `build_input` and the topics in `DiscoveryService._input`.
`owned_names` does not filter, so left-out repositories are still excluded from candidates.

**D5. The page edits a local draft.** The sync status also carries the latest separate analysis.
The dashboard polls it, shows "Analyzing your profile…" and says when it failed. A refused save (400)
reloads the list and keeps the draft: a running sync may have dropped a repository. Cancel restores it; Save is disabled without a change. On success
the repository list in the cache is updated and the profile follows through the data versions when the
analysis finishes. An error stays next to Save and keeps the draft. Leaving out everything is allowed:
the README and contributions can still give a profile.

**D6. A discovery run that is under way runs again after a separate analysis.** It planned its
searches from the old profile, and keeps that plan over a retry, so its request is not cleared by a
new claim. Its recommendations wait for the second run. After a sync nothing changes: an active
discovery is left alone.

## Risks / Trade-offs

- [Another open tab shows the old marks until its next load] → The profile itself updates there; the
  marks are a detail.
- [A repository that drops out and returns counts again] → Said in the proposal; keeping choices for
  repositories we no longer store would need a second table.
- [Saving often uses GitHub quota for discovery] → One active job at a time, and fresh repositories
  are not fetched again.

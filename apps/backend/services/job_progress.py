"""How far the running step of a job is, from the progress its service stores to resume
(step-progress-counts D1). Counts only: the metadata itself stays internal."""

from jobs.models import SyncJob
from services.jobs import DISCOVERY, SYNC

# (job type, step) → the metadata keys of what is done, and the key of everything to do. Each
# holds a list or an object with one entry per unit.
_UNITS: dict[tuple[str, str], tuple[tuple[str, ...], str]] = {
    (SYNC, "languages"): (("languages_done",), "repo_ids"),
    (SYNC, "dependencies"): (("dependencies_done",), "dependencies_ids"),
    (SYNC, "contributions"): (("contrib_done",), "contrib_plan"),
    (DISCOVERY, "search"): (("queries_done", "queries_skipped"), "plan"),
    (DISCOVERY, "analysis"): (("analyzed",), "analysis_plan"),
}


def step_progress(job: SyncJob) -> dict[str, int] | None:
    """``{"done", "total"}`` of the running step, or None when it has no units, does not know
    its total yet, or has nothing to do."""
    if job.status != SyncJob.Status.RUNNING:
        return None
    running = SyncJob.StepState.RUNNING
    step = next((name for name, state in job.steps.items() if state == running), "")
    if (job.job_type, step) not in _UNITS:
        return None
    done_keys, total_key = _UNITS[job.job_type, step]
    total = len(job.metadata.get(total_key) or ())
    if not total:
        return None
    done = sum(len(job.metadata.get(key) or ()) for key in done_keys)
    return {"done": min(done, total), "total": total}

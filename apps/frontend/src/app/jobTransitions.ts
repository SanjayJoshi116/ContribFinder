import type { QueryClient, QueryKey } from '@tanstack/react-query'

import { apiFetch } from '@/api/client'
import type { SyncJob } from '@/api/types'

const ACTIVE: ReadonlySet<SyncJob['status']> = new Set(['PENDING', 'RUNNING', 'RETRYING'])

export function isActive(job: SyncJob | null | undefined): boolean {
  return !!job && ACTIVE.has(job.status)
}

/** Running, but its worker stopped sending heartbeats (the server sets `stalled` only for a
 * RUNNING job). Still active: it is polled and never treated as finished (recovery resumes
 * it), but the user may start a sync over it. */
export function isStalled(job: SyncJob | null | undefined): boolean {
  return !!job?.stalled
}

/** Active and making progress: neither stalled nor waiting for a worker or a retry. */
export function isWorking(job: SyncJob | null | undefined): boolean {
  return !!job && isActive(job) && !job.stalled && !job.waiting && job.status !== 'RETRYING'
}

/** Polling a status in a hidden tab, for the tab title (`features/sync/tabTitle.ts`). */
export const HIDDEN_POLL_INTERVAL_MS = 15_000

/** `refetchInterval` of a pipeline status: `visibleMs` while a job is `active`, slower while the
 * tab is hidden, never when idle. Goes with `refetchIntervalInBackground`; coming back to the tab
 * fetches at once. */
export function pollInterval(active: boolean, visibleMs: number): number | false {
  if (!active) return false
  return document.hidden ? HIDDEN_POLL_INTERVAL_MS : visibleMs
}

const jobKey = (job: SyncJob | null | undefined) => `${job?.id ?? ''}:${job?.status ?? ''}`

// A sync status also carries the analysis that ran on its own.
const JOBS = ['job', 'analysis'] as const

/** Fetches the job status at `path` and refreshes what the job produces once it has finished.
 *
 * Runs inside the status query's `queryFn`, so it runs once per fetch however many components
 * show the status. It compares with the cached previous status: seeing the same finished job
 * again (focus, remount) refreshes nothing, and a job that started and finished between two
 * fetches still has a new id. Without a previous status the derived data is loading for the
 * first time anyway, and a status without a job (the user's data was deleted) finished nothing.
 * The request carries the query's `signal`: a cancelled fetch (a refetch of the same status, or
 * leaving the signed-in pages) stops before comparing, so only the fetch that replaces it can
 * refresh (APP-2, APP-3). The refresh is started, not awaited: the status must not wait on (or
 * hang with) the derived refetches, which can include other status queries. */
export async function fetchStatusAndRefresh<
  S extends Partial<Record<(typeof JOBS)[number], SyncJob | null>>,
>(
  queryClient: QueryClient,
  key: QueryKey,
  path: string,
  signal: AbortSignal,
  refresh: () => Promise<unknown>,
): Promise<S> {
  const previous = queryClient.getQueryData<S>(key)
  const status = await apiFetch<S>(path, { signal })
  const finished = JOBS.some((name) => {
    const job = status[name]
    return !!job && jobKey(previous?.[name]) !== jobKey(job) && !isActive(job)
  })
  if (!signal.aborted && previous !== undefined && finished) void refresh()
  return status
}

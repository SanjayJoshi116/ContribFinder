import { isActive } from '@/app/jobTransitions'
import { useDiscoveryStatus } from '@/features/discovery/api'
import { useRecommendationStatus } from '@/features/recommendations/api'

import { useSyncStatus } from './api'
import { STALLED_NOTICE, waitingText } from './messages'
import { useRetryTime } from './useRetryTime'

/** The jobs of the refresh pipeline in their order: sync → analysis → discovery →
 * recommendations. With `fetchStages` false the discovery and recommendation observers are
 * passive: the discovery card and the recommendation list fetch and poll them, and a second
 * active observer would refetch on mount. */
export function usePipelineJobs(fetchStages: boolean) {
  const sync = useSyncStatus()
  const discovery = useDiscoveryStatus(fetchStages)
  const recommendations = useRecommendationStatus(fetchStages)
  return [
    sync.data?.job,
    sync.data?.analysis,
    discovery.data?.job,
    recommendations.data?.job,
  ] as const
}

/** What the refresh pipeline is doing or waiting for, from the status queries the dashboard
 * already polls. Null when idle. Pass `fetchStages` true only while the discovery card and the
 * recommendation list will not be shown (profile loaded but not analyzed), so the stages are
 * still followed; false while the profile loads, since they mount right after. */
export function usePipelineText(fetchStages: boolean): string | null {
  const jobs = usePipelineJobs(fetchStages)
  const [syncJob, analysisJob, discoveryJob] = jobs
  // The first active job of the chain decides; a stalled or waiting one says so instead of its
  // stage.
  const current = jobs.find((job) => isActive(job))
  useRetryTime(current)
  if (!current) return null
  if (current.stalled) return `${STALLED_NOTICE}, or press Refresh.`
  const waiting = waitingText(current)
  if (waiting) return waiting
  if (current === analysisJob || (current === syncJob && current.steps.analysis === 'running')) {
    return 'Analyzing your profile…'
  }
  if (current === syncJob) return 'Syncing GitHub data…'
  return current === discoveryJob ? 'Finding projects…' : 'Preparing recommendations…'
}

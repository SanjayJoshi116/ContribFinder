import type { DiscoveryStatus, SyncJob } from '@/api/types'
import { isActive, isStalled } from '@/app/jobTransitions'
import {
  GITHUB_FAILURES,
  STALLED_NOTICE,
  gitHubFailureText,
  needsSignIn,
  retryTime,
  waitingText,
} from '@/features/sync/messages'
import { formatRelative } from '@/lib/format'

const GENERIC_FAILURE = 'Finding projects stopped unexpectedly. Refresh your profile to try again.'

/** The shared GitHub reason, then discovery's own next step. */
export function discoveryFailure(job: SyncJob): string {
  const failure = GITHUB_FAILURES[job.error_code]
  if (!failure) return GENERIC_FAILURE
  const time = retryTime(job)
  return gitHubFailureText(
    failure,
    'to find projects',
    time
      ? `Refresh after ${time} to look for projects again.`
      : 'We will look for projects again on your next refresh.',
  )
}

const STEP_UNITS: Record<string, string> = {
  search: 'searches done',
  analysis: 'projects checked',
}

/** "12 of 40 projects checked" for the running step of a run, or null when it counts nothing. */
export function discoveryProgress(job: SyncJob | null): string | null {
  if (!job?.progress || job.stalled) return null
  const step = Object.keys(STEP_UNITS).find((name) => job.steps[name] === 'running')
  return step ? `${job.progress.done} of ${job.progress.total} ${STEP_UNITS[step]}` : null
}

export interface DiscoveryMessage {
  text: string
  alert: boolean
  /** Signing in with GitHub again is the fix. */
  signIn?: boolean
}

/** One line describing the discovery state. Never a score, percentage or ranking. */
export function describeDiscovery(status: DiscoveryStatus, now?: number): DiscoveryMessage {
  const { job, pool, last_completed_at } = status
  // Stalled before active: a stopped worker is not progressing (matches the header).
  if (isStalled(job)) return { text: `${STALLED_NOTICE}, or press Refresh.`, alert: false }
  if (job && isActive(job)) {
    const text = waitingText(job) ?? 'Finding projects that match your profile…'
    return { text, alert: false }
  }
  if (job?.status === 'FAILED') {
    return { text: discoveryFailure(job), alert: true, signIn: needsSignIn(job.error_code) }
  }
  if (last_completed_at) {
    const noun = pool.eligible === 1 ? 'candidate project' : 'candidate projects'
    return {
      text: `${pool.eligible} ${noun} found · updated ${formatRelative(last_completed_at, now)}`,
      alert: false,
    }
  }
  return { text: "We'll look for projects after your profile is ready.", alert: false }
}

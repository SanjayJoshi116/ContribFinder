import type { ApiError } from '@/api/client'
import type { SyncCoverage, SyncJob, SyncStepState } from '@/api/types'
import { formatDateTime, formatTime } from '@/lib/format'

/** A stalled job (its worker stopped): the first sentence of every notice about it. */
export const STALLED_NOTICE =
  'Background work stopped. It resumes automatically within a few minutes'

export const STEP_LABELS: Record<string, string> = {
  profile: 'Profile',
  readme: 'Profile README',
  repositories: 'Repositories',
  languages: 'Languages',
  topics: 'Topics',
  dependencies: 'Dependencies',
  contributions: 'Contributions',
  analysis: 'Building profile',
}
export const STEP_ORDER = [
  'profile',
  'readme',
  'repositories',
  'languages',
  'topics',
  'dependencies',
  'contributions',
  'analysis',
] as const

export const STEP_STATE_LABELS: Record<SyncStepState, string> = {
  pending: 'Waiting',
  running: 'In progress',
  done: 'Done',
  not_found: 'Not found',
  skipped: 'Skipped',
  failed: 'Failed',
}

export interface FailureMessage {
  text: string
  /** Re-authorizing with GitHub is the fix (vs. simply retrying). */
  needsSignIn: boolean
}

export interface GitHubFailure {
  reason: string
  /** The sign-in that fixes it, when re-authorizing with GitHub is the fix. */
  signIn?: string
}

/** The reason with the page's next step: signing in `purpose` ("to search") when that is the fix,
 * else `retry`. */
export function gitHubFailureText(
  { reason, signIn }: GitHubFailure,
  purpose: string,
  retry: string,
): string {
  return `${reason} ${signIn ? `${signIn} ${purpose}.` : retry}`
}

/** The one reason per GitHub failure code, used by every page that shows one. Each page adds
 * its own next step (`gitHubFailureText`). */
export const GITHUB_FAILURES: Record<string, GitHubFailure> = {
  github_auth_invalid: {
    reason: 'GitHub access has expired or was revoked.',
    signIn: 'Sign in with GitHub again',
  },
  github_not_connected: {
    reason: 'Your GitHub account is not connected.',
    signIn: 'Sign in with GitHub',
  },
  github_rate_limited: { reason: 'GitHub is limiting requests right now.' },
  github_unavailable: { reason: 'GitHub is not responding right now.' },
}

/** Whether an error code (a failed job's or a rejected start's) is fixed by signing in. */
export function needsSignIn(code: string | undefined): boolean {
  return !!code && !!GITHUB_FAILURES[code]?.signIn
}

const SYNC_RETRY: Record<string, string> = {
  github_rate_limited: 'Please try again in a few minutes.',
  github_unavailable: 'Please try again shortly.',
}

const FAILURES: Record<string, FailureMessage> = {
  ...Object.fromEntries(
    Object.entries(GITHUB_FAILURES).map(([code, failure]) => [
      code,
      {
        text: gitHubFailureText(failure, 'to continue', SYNC_RETRY[code] ?? 'Please try again.'),
        needsSignIn: !!failure.signIn,
      },
    ]),
  ),
  analysis_failed: {
    text: 'Your GitHub data was synced, but your profile could not be built from it. Please try again.',
    needsSignIn: false,
  },
}

const GENERIC_FAILURE: FailureMessage = {
  text: 'The sync stopped unexpectedly. Please try again.',
  needsSignIn: false,
}

export function failureMessage(job: SyncJob): FailureMessage {
  if (job.status === 'CANCELLED') return { text: 'The sync was cancelled.', needsSignIn: false }
  return FAILURES[job.error_code] ?? GENERIC_FAILURE
}

const listOf = new Intl.ListFormat('en')

/** What the last completed sync could not read, or null when nothing is missing or known. */
export function coverageText(coverage: SyncCoverage | null | undefined): string | null {
  if (!coverage) return null
  const {
    repositories_read: read,
    repositories_total: total,
    repositories_unreadable: unreadable,
    repositories_truncated: truncated,
    unfinished_steps: unfinished,
  } = coverage
  const parts: string[] = []
  if (truncated || read < total)
    parts.push(`Read ${read} of ${truncated ? 'more than ' : ''}${total} repositories.`)
  if (unreadable)
    parts.push(
      `${unreadable} ${unreadable === 1 ? 'repository' : 'repositories'} could not be read completely.`,
    )
  if (unfinished.length) {
    const steps = listOf.format(unfinished.map((step) => STEP_LABELS[step] ?? step))
    parts.push(
      `Not finished because GitHub stopped answering: ${steps.toLowerCase()}. Refresh to add what is missing.`,
    )
  }
  return parts.join(' ') || null
}

/** The clock time `seconds` after `at`, with the date when it is another day. */
export function readyTime(seconds: number, at: number): string {
  const when = new Date(at + seconds * 1000)
  const sameDay = when.toDateString() === new Date(at).toDateString()
  return sameDay ? formatTime(when) : formatDateTime(when)
}

/** The message for a failed sync start, the same on the dashboard and onboarding (ROUTE-5).
 * A cooldown names the clock time from `at` (when the start was sent, close to the rejection),
 * so the text stays true while it is shown (ROUTE-6). */
export function startErrorText(error: ApiError, at: number): string {
  if (error.code === 'sync_cooldown' && error.retryAfter) {
    return `Your data was synced recently. You can refresh again after ${readyTime(error.retryAfter, at)}.`
  }
  return error.message
}

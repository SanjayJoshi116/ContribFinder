import type { ApiError } from '@/api/client'
import type { KeywordSearch, SyncJob } from '@/api/types'
import {
  GITHUB_FAILURES,
  STALLED_NOTICE,
  gitHubFailureText,
  readyTime,
  retryTime,
  waitingText,
} from '@/features/sync/messages'
import { countOf } from '@/lib/format'

const STEP_TEXT: [step: string, text: string][] = [
  ['search', 'Searching GitHub…'],
  ['analysis', 'Analyzing the projects found. This can take a minute or two…'],
  ['ranking', 'Matching the projects with your profile…'],
]

/** What an active search is doing now. */
export function progressText(job: SyncJob): string {
  if (job.stalled) return `${STALLED_NOTICE}, or start a new search.`
  const waiting = waitingText(job)
  if (waiting) return waiting
  return STEP_TEXT.find(([step]) => job.steps[step] === 'running')?.[1] ?? 'Starting the search…'
}

/** Why a search ended without results of its own, and what to do. */
export function searchFailure(job: SyncJob): string {
  if (job.status === 'CANCELLED') return 'The search was cancelled.'
  if (job.error_code === 'search_refused') {
    return 'GitHub could not search for this keyword. Try another one.'
  }
  const failure = GITHUB_FAILURES[job.error_code]
  if (!failure) return 'The search stopped unexpectedly. Please try again later.'
  const time = retryTime(job)
  return gitHubFailureText(
    failure,
    'to search',
    `Please try again ${time ? `after ${time}` : 'later'}.`,
  )
}

/** Why a search did not start. A cooldown names the clock time, counted from `at` (when the
 * start was sent), so the text stays true while it is shown. */
export function startSearchErrorText(error: ApiError, at: number): string {
  if (error.code === 'search_cooldown' && error.retryAfter) {
    return `You searched recently. You can search again after ${readyTime(error.retryAfter, at)}.`
  }
  if (error.code === 'validation_error') {
    return 'Use 2 to 100 characters: at most 5 words of letters, digits and . + # - _'
  }
  return error.message
}

const projects = (count: number) => countOf(count, 'project')

/** The outcome of a completed search in words. */
export function outcomeText(search: KeywordSearch): string {
  const { keyword, results, left_out_count, unchecked_count } = search
  const leftOut =
    left_out_count > 0
      ? ` ${projects(left_out_count)} found on GitHub ${left_out_count === 1 ? 'was' : 'were'} left out because they do not fit your profile.`
      : ''
  const unchecked =
    unchecked_count > 0
      ? ` ${projects(unchecked_count)} could not be checked. Try again later.`
      : ''
  if (results.length === 0) {
    return `No project found for “${keyword}” matches your profile.${leftOut}${unchecked} Try another keyword.`
  }
  return `${projects(results.length)} for “${keyword}” ${results.length === 1 ? 'matches' : 'match'} your profile.${leftOut}${unchecked}`
}

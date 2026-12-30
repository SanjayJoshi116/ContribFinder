import type { ApiError } from '@/api/client'
import type { KeywordSearch, SearchOutcome, SyncJob } from '@/api/types'
import { RULE_TEXT } from '@/features/recommendations/messages'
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
    return 'Use a keyword of 2 to 100 characters (at most 5 words of letters, digits and . + # - _), or one project as owner/name.'
  }
  return error.message
}

const projects = (count: number) => countOf(count, 'project')

const notRecommended = (why: string) => (name: string) =>
  `ContribFinder does not recommend ${name} because ${why}.`

/** What a search for one project found: about the profile and the rules, never a verdict on the
 * project. */
const PROJECT_TEXT: Record<SearchOutcome, (name: string) => string> = {
  match: (name) => `${name} matches your profile.`,
  no_match: (name) => `${name} does not match your public profile.`,
  not_found: (name) => `No public project named ${name} was found on GitHub. Check the spelling.`,
  own_repository: notRecommended('it is your own'),
  archived: notRecommended(RULE_TEXT.archived),
  fork: notRecommended(RULE_TEXT.fork),
  inactive: notRecommended(RULE_TEXT.inactive),
  no_license: notRecommended(RULE_TEXT.no_license),
  not_code: notRecommended(RULE_TEXT.not_code),
  dismissed: notRecommended('you hid it. You can restore it from your hidden projects'),
  restored: (name) => `You restored ${name}. Search again to see whether it matches your profile.`,
  unchecked: (name) => `${name} could not be checked. Try again later.`,
}

/** The outcome of a completed search in words. */
export function outcomeText(search: KeywordSearch): string {
  const { keyword, results, left_out_count, unchecked_count, incomplete, hidden_count } = search
  if (search.outcome) {
    const hiddenSince = search.outcome === 'match' && hidden_count > 0
    return PROJECT_TEXT[hiddenSince ? 'dismissed' : search.outcome](keyword ?? '')
  }
  const leftOut =
    left_out_count > 0
      ? ` ${projects(left_out_count)} found on GitHub ${left_out_count === 1 ? 'was' : 'were'} left out because they do not fit your profile.`
      : ''
  const unchecked =
    unchecked_count > 0
      ? ` ${projects(unchecked_count)} could not be checked. Try again later.`
      : ''
  const partly = incomplete
    ? ' GitHub answered only in part, so projects may be missing. Try again later.'
    : ''
  if (hidden_count > 0 && results.length === 0) {
    const all =
      hidden_count === 1
        ? `You hid the project for “${keyword}” that matches your profile. You can restore it from your hidden projects.`
        : `You hid all ${projects(hidden_count)} for “${keyword}” that match your profile. You can restore them from your hidden projects.`
    return `${all}${leftOut}${unchecked}${partly}`
  }
  const hidden =
    hidden_count > 0
      ? ` ${projects(hidden_count)} you hid ${hidden_count === 1 ? 'is' : 'are'} not shown.`
      : ''
  if (results.length === 0) {
    return `No project found for “${keyword}” matches your profile.${leftOut}${unchecked}${partly || ' Try another keyword.'}`
  }
  return `${projects(results.length)} for “${keyword}” ${results.length === 1 ? 'matches' : 'match'} your profile.${hidden}${leftOut}${unchecked}${partly}`
}

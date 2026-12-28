import { describe, expect, it } from 'vitest'

import { ApiError } from '@/api/client'
import type { SyncJob } from '@/api/types'
import { COMPLETED_JOB, COVERAGE } from '@/test/render'

import { coverageText, startErrorText, waitingText } from './messages'

const AT = new Date(2026, 10, 3, 14, 1, 0).getTime()
const clock = (date: Date, options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat(undefined, options).format(date)

describe('coverageText', () => {
  it('says nothing when everything was read or nothing is known', () => {
    expect(coverageText(COVERAGE)).toBeNull()
    expect(coverageText(null)).toBeNull()
  })

  it('counts capped and unreadable repositories', () => {
    expect(
      coverageText({
        ...COVERAGE,
        repositories_total: 240,
        repositories_read: 100,
        repositories_unreadable: 2,
      }),
    ).toBe('Read 100 of 240 repositories. 2 repositories could not be read completely.')
    expect(coverageText({ ...COVERAGE, repositories_unreadable: 1 })).toBe(
      '1 repository could not be read completely.',
    )
  })

  it('gives a cut-off list as a minimum', () => {
    expect(coverageText({ ...COVERAGE, repositories_truncated: true })).toBe(
      'Read 40 of more than 40 repositories.',
    )
  })

  it('says that contributions are incomplete, once', () => {
    const partial = { ...COVERAGE, contributions_incomplete: true }
    expect(coverageText(partial)).toBe(
      'GitHub returned only part of your contributions. Refresh to try again.',
    )
    expect(coverageText({ ...partial, unfinished_steps: ['contributions'] })).toBe(
      'Not finished because GitHub stopped answering: contributions. Refresh to add what is missing.',
    )
  })

  it('names unfinished steps and the way to complete them', () => {
    expect(coverageText({ ...COVERAGE, unfinished_steps: ['dependencies', 'contributions'] })).toBe(
      'Not finished because GitHub stopped answering: dependencies and contributions. Refresh to add what is missing.',
    )
  })
})

describe('waitingText', () => {
  const job = (fields: Partial<SyncJob>) => ({ ...COMPLETED_JOB, ...fields }) as SyncJob
  const due = (when: Date, error_code = 'github_rate_limited') =>
    waitingText(job({ status: 'RETRYING', error_code, retry_at: when.toISOString() }), AT)

  it('gives the reason and the clock time of the next attempt', () => {
    const when = new Date(2026, 10, 3, 14, 5, 0)
    const time = clock(when, { timeStyle: 'short' })
    expect(due(when)).toBe(`GitHub is limiting requests right now. Trying again at ${time}.`)
    expect(due(when, 'github_unavailable')).toBe(
      `GitHub is not responding right now. Trying again at ${time}.`,
    )
  })

  it('adds the date on another day', () => {
    const when = new Date(2026, 10, 4, 0, 3, 0)
    const time = clock(when, { dateStyle: 'medium', timeStyle: 'short' })
    expect(due(when)).toContain(`Trying again at ${time}.`)
  })

  it('names no time once it has passed, nor without one', () => {
    expect(due(new Date(2026, 10, 3, 14, 0, 0))).toBe(
      'GitHub is limiting requests right now. Trying again automatically.',
    )
    expect(waitingText(job({ status: 'RETRYING' }), AT)).toBe(
      'The work was interrupted. Trying again automatically.',
    )
  })

  it('says that a job nobody took waits to start', () => {
    expect(waitingText(job({ status: 'PENDING', waiting: true }), AT)).toMatch(/^Waiting to start/)
  })

  it('has nothing to say about a job that works or was just started', () => {
    expect(waitingText(job({ status: 'RUNNING' }), AT)).toBeNull()
    expect(waitingText(job({ status: 'PENDING' }), AT)).toBeNull()
  })
})

describe('startErrorText', () => {
  it('names the clock time a cooldown ends', () => {
    const error = new ApiError(429, 'sync_cooldown', 'A sync ran recently.', undefined, 240)
    const time = clock(new Date(2026, 10, 3, 14, 5, 0), { timeStyle: 'short' })

    expect(startErrorText(error, AT)).toBe(
      `Your data was synced recently. You can refresh again after ${time}.`,
    )
  })

  it('adds the date when the cooldown ends on another day', () => {
    const late = new Date(2026, 10, 3, 23, 59, 0).getTime()
    const error = new ApiError(429, 'sync_cooldown', 'A sync ran recently.', undefined, 240)
    const when = clock(new Date(2026, 10, 4, 0, 3, 0), { dateStyle: 'medium', timeStyle: 'short' })

    expect(startErrorText(error, late)).toBe(
      `Your data was synced recently. You can refresh again after ${when}.`,
    )
  })

  it('shows the message of any other error', () => {
    expect(startErrorText(new ApiError(503, 'unavailable', 'Try later.'), AT)).toBe('Try later.')
    expect(startErrorText(new ApiError(429, 'sync_cooldown', 'Wait.'), AT)).toBe('Wait.')
  })
})

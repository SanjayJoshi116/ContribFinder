import { describe, expect, it } from 'vitest'

import { ApiError } from '@/api/client'
import { COVERAGE } from '@/test/render'

import { coverageText, startErrorText } from './messages'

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

  it('names unfinished steps and the way to complete them', () => {
    expect(coverageText({ ...COVERAGE, unfinished_steps: ['dependencies', 'contributions'] })).toBe(
      'Not finished because GitHub stopped answering: dependencies and contributions. Refresh to add what is missing.',
    )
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

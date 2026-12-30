import { describe, expect, it } from 'vitest'

import { cardReasons } from './cardReasons'

const chosen = (...types: string[]) =>
  cardReasons(types.map((type) => ({ type }))).map((r) => r.type)

describe('cardReasons', () => {
  it.each([
    [
      ['skill', 'language', 'activity', 'interest', 'issue_availability'],
      ['skill', 'issue_availability', 'interest'],
    ],
    [
      ['skill', 'framework', 'interest', 'openness'],
      ['skill', 'interest', 'framework'],
    ],
    [
      ['skill', 'language', 'activity', 'openness'],
      ['skill', 'openness', 'language'],
    ],
    // The strongest reason about the fit leads, also when activity adds more.
    [
      ['activity', 'interest', 'framework', 'openness'],
      ['interest', 'framework', 'openness'],
    ],
    [
      ['skill', 'activity'],
      ['skill', 'activity'],
    ],
    [[], []],
  ])('of %j shows %j', (reasons, expected) => {
    expect(chosen(...reasons)).toEqual(expected)
  })
})

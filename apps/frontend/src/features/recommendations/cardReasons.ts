interface Reason {
  type: string
}

const MAX_REASONS = 3
const FIT = ['skill', 'language', 'framework', 'interest']
// Language repeats the skill reason, activity the card's footer: they only fill up.
const NEXT = ['interest', 'framework', 'openness']

export const ISSUE_REASON = 'issue_availability'

/** The reasons a card shows: three that say different things, from the stored list (highest
 * contribution first, at most one per type). The project page shows them all. */
export function cardReasons<R extends Reason>(reasons: readonly R[]): R[] {
  const of = (type: string) => reasons.find((r) => r.type === type)
  const wanted = [
    reasons.find((r) => FIT.includes(r.type)),
    of(ISSUE_REASON),
    ...NEXT.map(of),
    ...reasons,
  ].filter((r) => r !== undefined)
  return [...new Set(wanted)].slice(0, MAX_REASONS)
}

/** Whether a card states the matching issues as a reason, so their number is not shown again. */
export const saysIssues = (reasons: readonly Reason[]) =>
  reasons.some((r) => r.type === ISSUE_REASON)

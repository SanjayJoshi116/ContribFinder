import type { DismissReason, NotRecommendedReason } from '@/api/types'
import { RULE_TEXT } from '@/features/recommendations/messages'

/** Why a project was hidden, in the order shown. Recorded and reported, never used for ranking. */
export const DISMISS_REASON_TEXT: Record<DismissReason, string> = {
  not_my_stack: 'Not my stack',
  too_big: 'Too big',
  inactive: 'Inactive',
  already_know: 'Already know it',
}

export const DISMISS_REASONS = Object.keys(DISMISS_REASON_TEXT) as DismissReason[]

const because = (why: string) => `Not recommended because ${why}.`

/** Why a saved project is not recommended: only what is known, never a verdict on it. */
export const NOT_RECOMMENDED_TEXT: Record<NotRecommendedReason, string> = {
  matches: 'Matches your profile, but is not in your current recommendations.',
  no_match: 'Does not match your current profile.',
  archived: because(RULE_TEXT.archived),
  fork: because(RULE_TEXT.fork),
  inactive: because(RULE_TEXT.inactive),
  no_license: because(RULE_TEXT.no_license),
  not_code: because(RULE_TEXT.not_code),
  unavailable: because('it is not available on GitHub'),
  unknown: 'Not in your current recommendations.',
}

/** Shown next to the control whose request failed; cleared when it is tried again. */
export const FAILED_TEXT = {
  save: "Couldn't save.",
  // Unsaving takes the project off the saved list, the same as Remove there.
  unsave: "Couldn't remove.",
  dismiss: "Couldn't hide.",
  remove: "Couldn't remove.",
  restore: "Couldn't restore.",
  undo: "Undo didn't work.",
  reason: "Couldn't save the reason.",
  more: "Couldn't load more.",
} as const

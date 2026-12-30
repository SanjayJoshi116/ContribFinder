import type { DeveloperSkill, ProfileLanguage } from '@/api/types'

import type { Option } from '@/components/FilterSelect'
import { byAmountOfCode } from '@/features/profile/languages'

const MAX_OWN = 8

/** Language filter values are GitHub's language names, ignoring case, and only those in the skill
 * catalog: a language of the user's code counts when it is a skill of theirs too. */
export function ownLanguages(
  languages: readonly ProfileLanguage[],
  skills: readonly DeveloperSkill[],
): Option[] {
  const known = new Set(
    skills.filter((s) => s.skill.category === 'language').map((s) => s.skill.name.toLowerCase()),
  )
  return byAmountOfCode(languages)
    .filter(({ name }) => known.has(name.toLowerCase()))
    .map(({ name }) => ({ value: name.toLowerCase(), label: name }))
}

/** Framework filter values are catalog slugs; the API lists skills by strength of evidence. */
export function ownFrameworks(skills: readonly DeveloperSkill[]): Option[] {
  return skills
    .filter((s) => s.skill.category === 'framework')
    .map((s) => ({ value: s.skill.slug, label: s.skill.name }))
}

/** The user's own values first (up to 8), then the common ones not offered already. */
export function splitOptions(own: readonly Option[], common: readonly Option[]) {
  const shown = own.slice(0, MAX_OWN)
  return {
    own: shown,
    more: common.filter((option) => !shown.some(({ value }) => value === option.value)),
  }
}

/** The recommendations filtered by a skill, or null when no filter fits it. */
export function skillListPath(
  { skill }: DeveloperSkill,
  languages: readonly ProfileLanguage[],
): string | null {
  const name = skill.name.toLowerCase()
  const filter: Record<string, string> | null =
    skill.category === 'framework'
      ? { framework: skill.slug }
      : skill.category === 'language' && languages.some((l) => l.name.toLowerCase() === name)
        ? { language: name }
        : null
  return filter && `/app?${new URLSearchParams(filter)}#recommendations-heading`
}

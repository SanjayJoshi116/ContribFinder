import { ChevronRight } from 'lucide-react'
import { memo, useState } from 'react'
import { Link } from 'react-router'

import type { CatalogEntry, DeveloperSkill, ProfileLanguage } from '@/api/types'
import { skillListPath } from '@/features/recommendations/ownFilters'

import { EvidenceItem } from './EvidenceItem'
import {
  CATEGORY_LABELS,
  CATEGORY_LIST_NAMES,
  SKILL_SOURCE_LABELS,
  evidenceLabel,
  groupByCategory,
  lastSeenYear,
} from './evidence'
import { HideableEntries, type Hiding } from './HideableEntries'
import { withoutHidden } from './hiding'

/** One skill: a native disclosure (like interests). Keyed by slug, so its open state survives a
 * refetch that recreates the skill rows. The evidence list is built only while open: a skill can
 * have one row per supporting repository. */
function SkillBar({
  skill,
  languages,
  hiding,
}: {
  skill: DeveloperSkill
  languages: readonly ProfileLanguage[]
  hiding: Hiding
}) {
  const [open, setOpen] = useState(false)
  const name = skill.skill.name
  const label = evidenceLabel(skill.evidence_summary)
  const lastSeen = lastSeenYear(skill.evidence)
  const matches = skillListPath(skill, languages)
  // Bar length reflects the strength of evidence; no number is shown (SRS-2 §15).
  const width = `${Math.max(Math.round(skill.confidence * 100), 4)}%`
  return (
    <li>
      <details className="group" onToggle={(event) => setOpen(event.currentTarget.open)}>
        <summary className="hover:bg-secondary/60 grid cursor-pointer list-none grid-cols-[1rem_8rem_1fr] items-center gap-3 rounded px-1 py-1 text-left [&::-webkit-details-marker]:hidden">
          <ChevronRight className="size-4 transition-transform group-open:rotate-90" aria-hidden />
          <span className="truncate text-sm font-medium" title={name}>
            {name}
          </span>
          <span className="space-y-1">
            <span className="bg-secondary block h-2 overflow-hidden rounded-full" aria-hidden>
              <span className="bg-primary block h-full rounded-full" style={{ width }} />
            </span>
            <span className="text-muted-foreground block text-xs">
              <span>{label}</span>
              {lastSeen && <span> · last seen {lastSeen}</span>}
            </span>
          </span>
        </summary>
        {open && (
          <div className="mt-2 space-y-2 pl-6 text-sm">
            <ul className="space-y-1" aria-label={`Evidence for ${name}`}>
              {skill.evidence.map((item, index) => (
                <EvidenceItem
                  key={index}
                  label={SKILL_SOURCE_LABELS[item.source]}
                  repository={item.repository}
                  detail={item.detail}
                  observedAt={item.observed_at}
                />
              ))}
            </ul>
            <div className="flex flex-wrap items-center gap-3">
              {matches && (
                <Link to={matches} className="underline-offset-2 hover:underline">
                  Recommended projects with {name}
                </Link>
              )}
              {hiding.button(skill.skill)}
            </div>
          </div>
        )}
      </details>
      {hiding.failure(skill.skill)}
    </li>
  )
}

// memo: a refresh renders the dashboard again at every step of its progress.
export const SkillGroups = memo(function SkillGroups({
  skills,
  languages,
  hidden,
}: {
  skills: readonly DeveloperSkill[]
  languages: readonly ProfileLanguage[]
  hidden: readonly CatalogEntry[]
}) {
  const shown = withoutHidden(skills, hidden, ({ skill }) => skill)
  return (
    <HideableEntries kind="skills" hidden={hidden}>
      {(hiding) =>
        shown.length === 0 ? (
          <p className="text-muted-foreground text-sm">
            {hidden.length > 0
              ? 'No other skills detected.'
              : 'No skills detected from public data yet.'}
          </p>
        ) : (
          groupByCategory(shown).map(([category, group]) => (
            <section key={category} className="space-y-1">
              <h3 className="text-muted-foreground text-sm font-medium">
                {CATEGORY_LABELS[category]}
              </h3>
              <ul className="space-y-1" aria-label={CATEGORY_LIST_NAMES[category]}>
                {/* By slug: a re-analysis recreates the rows with new ids. */}
                {group.map((skill) => (
                  <SkillBar
                    key={skill.skill.slug}
                    skill={skill}
                    languages={languages}
                    hiding={hiding}
                  />
                ))}
              </ul>
            </section>
          ))
        )
      }
    </HideableEntries>
  )
})

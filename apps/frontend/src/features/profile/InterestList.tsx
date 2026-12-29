import { memo } from 'react'

import type { CatalogEntry, DeveloperInterest } from '@/api/types'

import { EvidenceItem } from './EvidenceItem'
import { INTEREST_SOURCE_LABELS } from './evidence'
import { HideableEntries } from './HideableEntries'
import { withoutHidden } from './hiding'

// memo: as SkillGroups.
export const InterestList = memo(function InterestList({
  interests,
  hidden,
}: {
  interests: readonly DeveloperInterest[]
  hidden: readonly CatalogEntry[]
}) {
  const shown = withoutHidden(interests, hidden, ({ interest }) => interest)
  return (
    <HideableEntries kind="interests" hidden={hidden}>
      {(hiding) =>
        shown.length === 0 ? (
          <p className="text-muted-foreground text-sm">
            {hidden.length > 0 ? 'No other interests detected.' : 'No interests detected yet.'}
          </p>
        ) : (
          <ul className="space-y-2" aria-label="Interests">
            {/* By slug: a re-analysis recreates the rows with new ids. */}
            {shown.map(({ interest, evidence }) => (
              <li key={interest.slug}>
                <details className="rounded-lg border px-3 py-2">
                  <summary className="cursor-pointer text-sm">
                    <span className="font-medium">{interest.name}</span>
                    <span className="text-muted-foreground">
                      {' '}
                      · {evidence.length} {evidence.length === 1 ? 'signal' : 'signals'}
                    </span>
                  </summary>
                  <div className="mt-2 space-y-2 text-sm">
                    <ul className="space-y-1" aria-label={`Evidence for ${interest.name}`}>
                      {evidence.map((item, index) => (
                        <EvidenceItem
                          key={index}
                          label={INTEREST_SOURCE_LABELS[item.source]}
                          repository={item.repository}
                          detail={item.detail}
                          observedAt={item.observed_at}
                        />
                      ))}
                    </ul>
                    {hiding.button(interest)}
                  </div>
                </details>
                {hiding.failure(interest)}
              </li>
            ))}
          </ul>
        )
      }
    </HideableEntries>
  )
})

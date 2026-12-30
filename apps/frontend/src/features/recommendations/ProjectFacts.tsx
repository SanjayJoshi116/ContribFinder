import type { Recommendation } from '@/api/types'
import { ExternalLink } from '@/components/ExternalLink'
import { Fact } from '@/components/Fact'
import { recordFeedback } from '@/features/feedback/api'

import { SETUP_LABELS, UNAVAILABLE } from './messages'

/** Detection only looks at the root, so absence reads "Not found", never "No". */
function foundOrNot(value: boolean | null | undefined): string {
  if (value === null || value === undefined) return UNAVAILABLE
  return value ? 'Found' : 'Not found'
}

export function SetupFacts({ setup }: { setup: Recommendation['setup'] }) {
  return (
    <div className="space-y-2">
      <h3 className="text-sm font-medium">Setup</h3>
      <dl>
        {(Object.keys(SETUP_LABELS) as (keyof typeof SETUP_LABELS)[]).map((key) => (
          <Fact key={key} term={SETUP_LABELS[key]} value={foundOrNot(setup[key])} />
        ))}
      </dl>
      <p className="text-muted-foreground text-xs">
        Looked for at the repository root only: tests kept next to the code are not seen.
      </p>
    </div>
  )
}

export function ContributingGuideLink({
  url,
  recommendationId,
}: {
  url: string
  recommendationId: number
}) {
  return (
    <ExternalLink
      href={url}
      className="underline-offset-2 hover:underline"
      onOpen={() => recordFeedback(recommendationId, 'opened_repository')}
    >
      Read the contributing guide
    </ExternalLink>
  )
}

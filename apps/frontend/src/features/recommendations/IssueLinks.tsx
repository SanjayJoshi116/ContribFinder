import type { KeywordSearchResult } from '@/api/types'
import { ExternalLink } from '@/components/ExternalLink'
import { countOf } from '@/lib/format'

import { CONTRIBUTION_TYPE_TEXT } from './messages'

/** The relevant issues of a project that is not recommended, so without an issue page: listed on
 * request, each linked to GitHub. Nothing without issues. */
export function IssueLinks({ issues }: { issues: KeywordSearchResult['issues'] }) {
  if (issues.length === 0) return null
  return (
    <details className="text-sm">
      <summary className="cursor-pointer">{countOf(issues.length, 'relevant issue')}</summary>
      <ul className="mt-2 space-y-1">
        {issues.map((issue) => (
          <li key={issue.number}>
            <ExternalLink href={issue.url} className="underline-offset-2 hover:underline">
              {issue.title}
            </ExternalLink>{' '}
            <span className="text-muted-foreground text-xs">
              #{issue.number} · {CONTRIBUTION_TYPE_TEXT[issue.contribution_type]}
            </span>
          </li>
        ))}
      </ul>
    </details>
  )
}

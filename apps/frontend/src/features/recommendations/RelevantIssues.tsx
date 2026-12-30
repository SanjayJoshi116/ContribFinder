import type { ReactNode } from 'react'
import { Link } from 'react-router'

import type { RelevantIssue } from '@/api/types'

import {
  CONTRIBUTION_TYPE_TEXT,
  difficultyText,
  OPENED_BY_PROJECT,
  offeredText,
  openPullRequestText,
} from './messages'

/** What is known about work on an issue; nothing is said about what was not seen. */
export function IssueNotes({
  issue,
  className,
}: {
  issue: Pick<RelevantIssue, 'opened_by_project' | 'offered_at' | 'open_pull_request_updated_at'>
  className: string
}) {
  return (
    <>
      {issue.opened_by_project && <p className={className}>{OPENED_BY_PROJECT}</p>}
      {issue.offered_at && <p className={className}>{offeredText(issue.offered_at)}</p>}
      {issue.open_pull_request_updated_at && (
        <p className={className}>{openPullRequestText(issue.open_pull_request_updated_at)}</p>
      )}
    </>
  )
}

/** One issue of a list; `project` names its project where the list holds several. */
export function IssueEntry({
  issue,
  project,
  state,
}: {
  issue: RelevantIssue
  project?: ReactNode
  state?: unknown
}) {
  return (
    <li className="space-y-0.5 rounded border p-2 text-sm">
      <Link
        to={`/app/issues/${issue.id}`}
        state={state}
        className="font-medium break-words hover:underline"
      >
        #{issue.number} {issue.title}
      </Link>
      {project}
      <p className="text-muted-foreground text-xs">
        Type: {CONTRIBUTION_TYPE_TEXT[issue.contribution_type]}
        {issue.difficulty !== 'unknown' && ` · Difficulty: ${difficultyText(issue.difficulty)}`}
      </p>
      {issue.reasons[0] && <p className="text-xs">{issue.reasons[0].text}</p>}
      <IssueNotes issue={issue} className="text-xs" />
    </li>
  )
}

/** Issues picked for the developer: part of ContribFinder's analysis, best first. `matching` is
 * how many fit before the best were kept (0 when it was not recorded). */
export function RelevantIssues({
  issues,
  matching,
}: {
  issues: RelevantIssue[]
  matching: number
}) {
  return (
    <div className="space-y-2">
      {/* Focusable for the card's "N relevant issues" link (useScrollToHash). */}
      <h3 id="relevant-issues" tabIndex={-1} className="scroll-mt-4 text-sm font-medium">
        Relevant issues
      </h3>
      {matching > issues.length && (
        <p className="text-muted-foreground text-xs">
          {issues.length} of {matching} matching issues
        </p>
      )}
      {issues.length === 0 ? (
        <p className="text-muted-foreground text-sm">
          No open issues matching your profile were found in this project.
        </p>
      ) : (
        <ul className="space-y-2" aria-labelledby="relevant-issues">
          {issues.map((issue) => (
            <IssueEntry key={issue.id} issue={issue} />
          ))}
        </ul>
      )}
    </div>
  )
}

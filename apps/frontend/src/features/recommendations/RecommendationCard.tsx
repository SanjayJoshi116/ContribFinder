import { Link } from 'react-router'

import type { Recommendation } from '@/api/types'
import { ExternalLink } from '@/components/ExternalLink'
import { recordFeedback } from '@/features/feedback/api'
import {
  DismissButton,
  type DismissedProject,
  SaveButton,
} from '@/features/feedback/RecommendationActions'
import { countOf } from '@/lib/format'
import { cn } from '@/lib/utils'

import { ISSUE_REASON, cardReasons, saysIssues } from './cardReasons'
import { ACTIVITY_TEXT, MATCH_TEXT, issueLanguageText, setupLine } from './messages'
import type { FromList } from './navigation'

const MAX_TECHNOLOGIES = 8

export function MatchBadge({ label }: { label: Recommendation['match_label'] }) {
  return (
    <span
      className={cn(
        'rounded-full border px-2 py-0.5 text-xs font-medium whitespace-nowrap',
        label === 'strong' && 'border-primary text-primary',
      )}
    >
      {MATCH_TEXT[label]}
    </span>
  )
}

/** The project entered the list with the last refresh or since. */
export function NewBadge() {
  return (
    <span className="bg-secondary rounded-full px-2 py-0.5 text-xs font-medium whitespace-nowrap">
      New
    </span>
  )
}

/** Shown only when it is stored: contributions can be missing from the data. */
export function PastContribution() {
  return <p className="text-muted-foreground text-xs">You contributed here before</p>
}

export function TechnologyChips({
  technologies,
  limit,
}: {
  technologies: Recommendation['technologies']
  limit?: number
}) {
  const shown = limit ? technologies.slice(0, limit) : technologies
  if (shown.length === 0) return null
  return (
    <ul className="flex flex-wrap gap-1.5" aria-label="Technologies">
      {shown.map((tech) => (
        <li
          key={tech.slug}
          className={cn(
            'rounded border px-1.5 py-0.5 text-xs',
            tech.matched ? 'bg-secondary font-medium' : 'text-muted-foreground',
          )}
          title={tech.matched ? 'In your profile' : undefined}
        >
          {tech.name}
          {tech.matched && <span className="sr-only"> (in your profile)</span>}
        </li>
      ))}
    </ul>
  )
}

/** A card's body: description, technologies and the reasons that set the project apart. The one
 * about matching issues links to them when `issuesLink` is given. */
export function MatchSummary({
  repository,
  technologies,
  reasons,
  issuesLink,
}: {
  repository: Pick<Recommendation['repository'], 'description'>
  technologies: Recommendation['technologies']
  reasons: readonly { type: string; text: string }[]
  issuesLink?: { to: string; state: FromList }
}) {
  const chosen = cardReasons(reasons)
  return (
    <>
      {repository.description && <p className="text-sm">{repository.description}</p>}
      <TechnologyChips technologies={technologies} limit={MAX_TECHNOLOGIES} />
      {chosen.length > 0 && (
        <ul className="list-disc space-y-1 pl-5 text-sm" aria-label="Why it matches">
          {chosen.map((reason) => (
            <li key={reason.type}>
              {issuesLink && reason.type === ISSUE_REASON ? (
                <Link {...issuesLink} className="underline-offset-2 hover:underline">
                  {reason.text}
                </Link>
              ) : (
                reason.text
              )}
            </li>
          ))}
        </ul>
      )}
    </>
  )
}

/** Why a repository is recommended comes first; there is no score to show. */
export function RecommendationCard({
  recommendation,
  onDismissed,
  back,
}: {
  recommendation: Recommendation
  onDismissed: (project: DismissedProject) => void
  /** Navigation state for the detail links: the list page and filters to return to. */
  back: FromList
}) {
  const { repository, activity_label } = recommendation
  const headingId = `recommendation-${recommendation.id}`
  const setup = setupLine(recommendation.setup)
  const issuesLink = {
    to: `/app/recommendations/${recommendation.id}#relevant-issues`,
    state: back,
  }
  return (
    <article aria-labelledby={headingId} className="space-y-3 rounded-md border p-4">
      <header className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h3 id={headingId} className="font-medium break-words">
            <Link
              to={`/app/recommendations/${recommendation.id}`}
              state={back}
              className="hover:underline"
            >
              {repository.name}
            </Link>
          </h3>
          <p className="text-muted-foreground text-xs">{repository.owner}</p>
          {recommendation.contributed && <PastContribution />}
        </div>
        <div className="flex flex-wrap gap-2">
          {recommendation.is_new && <NewBadge />}
          <MatchBadge label={recommendation.match_label} />
        </div>
      </header>
      <MatchSummary {...recommendation} issuesLink={issuesLink} />
      <footer className="text-muted-foreground flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
        {activity_label && <span>{ACTIVITY_TEXT[activity_label]}</span>}
        {setup && <span>{setup}</span>}
        {recommendation.issue_language && (
          <span>{issueLanguageText(recommendation.issue_language)}</span>
        )}
        {recommendation.relevant_issue_count > 0 && !saysIssues(recommendation.reasons) && (
          <Link
            {...issuesLink}
            className="text-foreground rounded-full border px-2 py-0.5 hover:underline"
          >
            {countOf(recommendation.relevant_issue_count, 'relevant issue')}
          </Link>
        )}
        <ExternalLink
          href={repository.html_url}
          className="text-foreground underline-offset-2 hover:underline"
          onOpen={() => recordFeedback(recommendation.id, 'opened_repository')}
        >
          Open on GitHub
        </ExternalLink>
        <span className="ml-auto flex gap-2">
          <SaveButton recommendation={recommendation} />
          <DismissButton recommendation={recommendation} onDismissed={onDismissed} />
        </span>
      </footer>
    </article>
  )
}

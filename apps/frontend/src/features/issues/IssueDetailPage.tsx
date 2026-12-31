import { Link, useLocation } from 'react-router'

import type { IssueDetail } from '@/api/types'
import { ExternalLink } from '@/components/ExternalLink'
import { Fact } from '@/components/Fact'
import { DetailLoaded } from '@/components/Loaded'
import { recordFeedback } from '@/features/feedback/api'
import { CONTRIBUTION_TYPE_TEXT, difficultyText } from '@/features/recommendations/messages'
import { issueListPath } from '@/features/recommendations/navigation'
import { ContributingGuideLink, SetupFacts } from '@/features/recommendations/ProjectFacts'
import { MatchBadge } from '@/features/recommendations/RecommendationCard'
import { IssueNotes } from '@/features/recommendations/RelevantIssues'
import { formatDate } from '@/lib/format'
import { cn } from '@/lib/utils'

import { useIssue } from './api'
import { contributionBasis, difficultyBasis } from './evidence'

const NO_TECHNOLOGIES = 'No technologies mentioned'

/** One relevant issue: GitHub's data kept visibly apart from ContribFinder's analysis. The
 * description is shown as plain text (React escapes it), never rendered as HTML. */
export function IssueDetailPage({ id }: { id: number }) {
  // A failed refetch keeps the issue shown; a 404 means it left the recommendation (FI-3).
  return (
    <DetailLoaded
      query={useIssue(id)}
      gone="This issue is no longer among your relevant issues. Issues change as projects are refreshed."
      failed="Could not load this issue."
    >
      {(issue) => <IssueView issue={issue} />}
    </DetailLoaded>
  )
}

function IssueView({ issue }: { issue: IssueDetail }) {
  const { github, project, analysis, id: issueId } = issue
  const { recommendation } = analysis
  const basis = difficultyBasis(analysis)
  const projectPath = `/app/recommendations/${recommendation.id}`
  const list = issueListPath(useLocation().state)
  return (
    <>
      <Link to={list ?? projectPath} className="text-muted-foreground text-sm hover:underline">
        ← Back to {list ? 'issues' : recommendation.repository_full_name}
      </Link>

      <header className="space-y-2">
        <h1 className="text-2xl font-semibold break-words">{github.title}</h1>
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <span className="text-muted-foreground wrap-anywhere">
            {github.repository_full_name} #{github.number}
          </span>
          <MatchBadge label={recommendation.match_label} />
          <ExternalLink
            href={github.url}
            className="underline-offset-2 hover:underline"
            onOpen={() => recordFeedback(recommendation.id, 'opened_issue', { issue_id: issueId })}
          >
            Open on GitHub
          </ExternalLink>
          {list && (
            <Link to={projectPath} className="underline-offset-2 hover:underline">
              About this project
            </Link>
          )}
          {project.contributing_url && (
            <ContributingGuideLink
              url={project.contributing_url}
              recommendationId={recommendation.id}
            />
          )}
        </div>
        <IssueNotes issue={github} className="text-sm" />
      </header>

      <section className="space-y-4 rounded-md border p-4" aria-labelledby="analysis-heading">
        <h2 id="analysis-heading" className="font-medium">
          ContribFinder analysis
        </h2>
        <div className="space-y-2">
          <h3 className="text-sm font-medium">Why it matches</h3>
          <ul className="list-disc space-y-1 pl-5 text-sm">
            {analysis.reasons.map((reason) => (
              <li key={reason.type}>{reason.text}</li>
            ))}
          </ul>
        </div>
        <dl>
          <Fact
            term="Contribution type"
            value={CONTRIBUTION_TYPE_TEXT[analysis.contribution_type]}
            note={contributionBasis(analysis)}
          />
          <Fact
            term="Difficulty"
            value={difficultyText(analysis.difficulty)}
            note={basis.length > 0 ? `Based on: ${basis.join(', ')}` : null}
          />
        </dl>
        <div className="space-y-2">
          <h3 className="text-sm font-medium">Technologies mentioned</h3>
          {analysis.technologies.length > 0 ? (
            <>
              <p className="text-muted-foreground text-xs">Highlighted ones are in your profile.</p>
              <ul className="flex flex-wrap gap-1.5" aria-label="Technologies">
                {analysis.technologies.map((tech) => (
                  <li
                    key={tech.slug}
                    className={cn(
                      'rounded border px-1.5 py-0.5 text-xs',
                      tech.matched ? 'bg-secondary font-medium' : 'text-muted-foreground',
                    )}
                  >
                    {tech.name}
                    {tech.matched && <span className="sr-only"> (in your profile)</span>}
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <p className="text-muted-foreground text-sm">{NO_TECHNOLOGIES}</p>
          )}
        </div>
      </section>

      <section className="space-y-4 rounded-md border p-4" aria-labelledby="github-heading">
        <h2 id="github-heading" className="font-medium">
          From GitHub
        </h2>
        <div className="space-y-2">
          <h3 className="text-sm font-medium">Labels</h3>
          {github.labels.length > 0 ? (
            <ul className="flex flex-wrap gap-1.5" aria-label="Labels">
              {github.labels.map((label) => (
                <li key={label} className="rounded border px-1.5 py-0.5 text-xs">
                  {label}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-muted-foreground text-sm">No labels</p>
          )}
        </div>
        <dl>
          <Fact term="State" value={github.state === 'open' ? 'Open' : github.state} />
          <Fact term="Comments" value={String(github.comments)} />
          {github.created_at && <Fact term="Opened" value={formatDate(github.created_at)} />}
          {github.updated_at && <Fact term="Last updated" value={formatDate(github.updated_at)} />}
        </dl>
        <SetupFacts setup={project.setup} />
        <div className="space-y-2">
          <h3 className="text-sm font-medium">Description</h3>
          {github.body ? (
            <pre
              data-testid="issue-body"
              className="bg-muted max-h-[32rem] overflow-auto rounded p-3 font-sans text-sm whitespace-pre-wrap"
            >
              {github.body}
            </pre>
          ) : (
            <p className="text-muted-foreground text-sm">No description.</p>
          )}
        </div>
      </section>
    </>
  )
}

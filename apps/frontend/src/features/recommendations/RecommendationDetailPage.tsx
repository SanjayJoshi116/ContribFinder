import { useEffect, useRef } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'

import type { RecommendationDetail } from '@/api/types'
import { ExternalLink } from '@/components/ExternalLink'
import { Fact } from '@/components/Fact'
import { DetailLoaded } from '@/components/Loaded'
import { recordFeedback } from '@/features/feedback/api'
import { countOf, formatDate } from '@/lib/format'
import { useScrollToHash } from '@/lib/useScrollToHash'
import {
  type DismissedProject,
  DismissButton,
  SaveButton,
} from '@/features/feedback/RecommendationActions'

import { useRecommendation } from './api'
import { RelevantIssues } from './RelevantIssues'
import {
  ACTIVITY_TEXT,
  SIZE_TEXT,
  UNAVAILABLE,
  issueLanguageText,
  occasionalContributorsText,
  shareText,
} from './messages'
import { listPath } from './navigation'
import { ContributingGuideLink, SetupFacts } from './ProjectFacts'
import { MatchBadge, NewBadge, PastContribution, TechnologyChips } from './RecommendationCard'

const OPENNESS_LABELS: [keyof RecommendationDetail['openness'], string][] = [
  ['contributing', 'Contributing guide'],
  ['code_of_conduct', 'Code of conduct'],
  ['issue_templates', 'Issue templates'],
  ['pull_request_template', 'Pull request template'],
  ['good_first_issue', '"good first issue" label'],
  ['help_wanted', '"help wanted" label'],
]

function yesNo(value: boolean | null | undefined): string {
  if (value === null || value === undefined) return UNAVAILABLE
  return value ? 'Yes' : 'No'
}

function count(value: number | null | undefined, unit: string): string {
  if (value === null || value === undefined) return UNAVAILABLE
  return countOf(value, unit)
}

function ActivityFacts({ signals }: { signals: RecommendationDetail['activity_signals'] }) {
  if (!signals) return <p className="text-muted-foreground text-sm">{UNAVAILABLE}</p>
  return (
    <dl>
      <Fact
        term="Last push"
        value={
          signals.days_since_push === null || signals.days_since_push === undefined
            ? UNAVAILABLE
            : signals.days_since_push === 0
              ? 'Today'
              : `${count(signals.days_since_push, 'day')} ago`
        }
      />
      <Fact term="Commits in 90 days" value={count(signals.commits_90d, 'commit')} />
      <Fact
        term="Merged pull requests in 90 days"
        value={count(signals.prs_merged_90d, 'pull request')}
      />
      <Fact
        term="Occasional contributors with a merged pull request in 90 days"
        value={occasionalContributorsText(
          signals.occasional_mergers_90d,
          signals.prs_sample_capped,
        )}
      />
      <Fact term="Contributors" value={count(signals.contributors, 'contributor')} />
      <Fact
        term="Latest release"
        value={signals.latest_release_at ? formatDate(signals.latest_release_at) : 'None'}
      />
      <Fact term="Open issues and pull requests" value={String(signals.open_issues)} />
    </dl>
  )
}

function LanguageBar({ languages }: { languages: RecommendationDetail['languages'] }) {
  if (languages.length === 0) return <p className="text-muted-foreground text-sm">{UNAVAILABLE}</p>
  return (
    <ul className="space-y-1" aria-label="Languages by amount of code">
      {languages.slice(0, 6).map((lang) => (
        <li key={lang.language} className="flex items-center gap-2 text-sm">
          <span className="w-28 shrink-0 truncate">{lang.language}</span>
          <span className="bg-secondary h-2 flex-1 rounded" aria-hidden="true">
            <span
              className="bg-primary block h-2 rounded"
              style={{ width: `${Math.max(2, Math.round(lang.share * 100))}%` }}
            />
          </span>
          <span className="w-16 shrink-0 text-right tabular-nums">{shareText(lang.share)}</span>
        </li>
      ))}
    </ul>
  )
}

/** One recommendation: GitHub's facts kept visibly apart from ContribFinder's analysis. */
export function RecommendationDetailPage({ id }: { id: number }) {
  const navigate = useNavigate()
  // The list page and filters this page was opened from (a card link), else the first page.
  const back = listPath(useLocation().state)
  const recommendation = useRecommendation(id)
  const loadedId = recommendation.data?.id
  const viewed = useRef<number | null>(null)
  useScrollToHash(recommendation.isSuccess)
  // A dismissal confirmed after the user left this page must not pull them back to the list.
  const mounted = useRef(false)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  // One view per page visit (the backend also de-duplicates within a window).
  useEffect(() => {
    if (loadedId !== undefined && viewed.current !== loadedId) {
      viewed.current = loadedId
      recordFeedback(loadedId, 'viewed')
    }
  }, [loadedId])

  // A failed refetch keeps the page; a 404 means the recommendation is gone (CR-1).
  return (
    <DetailLoaded
      query={recommendation}
      gone="This recommendation no longer exists. Recommendations change as your profile and projects are refreshed."
      failed="Could not load this recommendation."
    >
      {(rec) => (
        <RecommendationView
          rec={rec}
          back={back}
          onDismissed={(project) => {
            if (mounted.current) void navigate(back, { state: { dismissed: project } })
          }}
        />
      )}
    </DetailLoaded>
  )
}

function RecommendationView({
  rec,
  back,
  onDismissed,
}: {
  rec: RecommendationDetail
  back: string
  onDismissed: (project: DismissedProject) => void
}) {
  const { repository } = rec
  return (
    <>
      <Link to={back} className="text-muted-foreground text-sm hover:underline">
        ← Back to recommendations
      </Link>

      <header className="space-y-2">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-semibold wrap-anywhere">{repository.full_name}</h1>
          <MatchBadge label={rec.match_label} />
          {rec.is_new && <NewBadge />}
        </div>
        {rec.contributed && <PastContribution />}
        {repository.description && (
          <p className="text-muted-foreground">{repository.description}</p>
        )}
        <div className="flex flex-wrap items-center gap-3">
          <ExternalLink
            href={repository.html_url}
            className="text-sm underline-offset-2 hover:underline"
            onOpen={() => recordFeedback(rec.id, 'opened_repository')}
          >
            Open on GitHub
          </ExternalLink>
          <SaveButton recommendation={rec} />
          <DismissButton recommendation={rec} onDismissed={onDismissed} />
        </div>
      </header>

      <section className="space-y-4 rounded-md border p-4" aria-labelledby="analysis-heading">
        <h2 id="analysis-heading" className="font-medium">
          ContribFinder analysis
        </h2>
        <div className="space-y-2">
          <h3 className="text-sm font-medium">Why it matches</h3>
          {rec.reasons.length > 0 ? (
            <ul className="list-disc space-y-1 pl-5 text-sm">
              {rec.reasons.map((reason) => (
                <li key={reason.type}>{reason.text}</li>
              ))}
            </ul>
          ) : (
            <p className="text-muted-foreground text-sm">{UNAVAILABLE}</p>
          )}
        </div>
        <div className="space-y-2">
          <h3 className="text-sm font-medium">Technologies</h3>
          <p className="text-muted-foreground text-xs">Highlighted ones are in your profile.</p>
          <TechnologyChips technologies={rec.technologies} />
        </div>
        <p className="text-muted-foreground text-sm">
          {rec.activity_label ? ACTIVITY_TEXT[rec.activity_label] : 'Activity unknown'} ·{' '}
          {SIZE_TEXT[rec.size]}
        </p>
        {rec.issue_language && <p className="text-sm">{issueLanguageText(rec.issue_language)}</p>}
        <RelevantIssues issues={rec.issues} matching={rec.matching_issue_count} />
      </section>

      <section className="space-y-4 rounded-md border p-4" aria-labelledby="github-heading">
        <h2 id="github-heading" className="font-medium">
          From GitHub
        </h2>
        <dl>
          <Fact term="Owner" value={repository.owner} />
          <Fact term="Stars" value={String(repository.stars)} />
          <Fact term="License" value={repository.license || UNAVAILABLE} />
        </dl>
        <div className="space-y-2">
          <h3 className="text-sm font-medium">Topics</h3>
          {repository.topics.length > 0 ? (
            <ul className="flex flex-wrap gap-1.5">
              {repository.topics.map((topic) => (
                <li key={topic} className="rounded border px-1.5 py-0.5 text-xs wrap-anywhere">
                  {topic}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-muted-foreground text-sm">No topics</p>
          )}
        </div>
        <div className="space-y-2">
          <h3 className="text-sm font-medium">Languages</h3>
          <LanguageBar languages={rec.languages} />
        </div>
        <div className="space-y-2">
          <h3 className="text-sm font-medium">Activity</h3>
          <ActivityFacts signals={rec.activity_signals} />
        </div>
        <div className="space-y-2">
          <h3 className="text-sm font-medium">Contribution guidelines</h3>
          <dl>
            {OPENNESS_LABELS.map(([key, label]) => (
              <Fact
                key={key}
                term={label}
                value={yesNo(rec.openness[key])}
                note={
                  key === 'contributing' &&
                  rec.contributing_url && (
                    <ContributingGuideLink url={rec.contributing_url} recommendationId={rec.id} />
                  )
                }
              />
            ))}
          </dl>
        </div>
        <SetupFacts setup={rec.setup} />
        <div className="space-y-2">
          <h3 className="text-sm font-medium">README</h3>
          {rec.readme_excerpt ? (
            <p className="text-sm whitespace-pre-line">{rec.readme_excerpt}</p>
          ) : (
            <p className="text-muted-foreground text-sm">No README available.</p>
          )}
        </div>
      </section>
    </>
  )
}

import { type SubmitEvent, useState } from 'react'
import { Link } from 'react-router'

import type { KeywordSearch, KeywordSearchResult } from '@/api/types'
import { isActive, isStalled } from '@/app/jobTransitions'
import { ExternalLink } from '@/components/ExternalLink'
import { Loaded } from '@/components/Loaded'
import { Button } from '@/components/ui/button'
import { SignInAgain } from '@/features/auth/SignInAgain'
import {
  type DismissedProject,
  DismissUndo,
  ResultActions,
} from '@/features/feedback/RecommendationActions'
import { saysIssues } from '@/features/recommendations/cardReasons'
import { IssueLinks } from '@/features/recommendations/IssueLinks'
import { ACTIVITY_TEXT } from '@/features/recommendations/messages'
import { MatchBadge, MatchSummary } from '@/features/recommendations/RecommendationCard'
import { needsSignIn } from '@/features/sync/messages'
import { useRetryTime } from '@/features/sync/useRetryTime'
import { countOf, formatDateTime } from '@/lib/format'

import { useKeywordSearch, useStartKeywordSearch } from './api'
import { outcomeText, progressText, searchFailure, startSearchErrorText } from './messages'

function ResultCard({
  result,
  onDismissed,
}: {
  result: KeywordSearchResult
  onDismissed: (project: DismissedProject) => void
}) {
  const { repository, activity_label, issues, relevant_issue_count: count } = result
  const headingId = `search-result-${result.repository_id}`
  return (
    <article aria-labelledby={headingId} className="space-y-3 rounded-md border p-4">
      <header className="flex flex-wrap items-start justify-between gap-2">
        <h3 id={headingId} className="min-w-0 font-medium break-words">
          {repository.full_name}
        </h3>
        <MatchBadge label={result.match_label} />
      </header>
      <MatchSummary {...result} />
      <IssueLinks issues={issues} />
      <footer className="text-muted-foreground flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
        {activity_label && <span>{ACTIVITY_TEXT[activity_label]}</span>}
        {count > 0 && issues.length === 0 && !saysIssues(result.reasons) && (
          <span>{countOf(count, 'relevant issue')}</span>
        )}
        <ExternalLink
          href={repository.html_url}
          className="text-foreground underline-offset-2 hover:underline"
        >
          Open on GitHub
        </ExternalLink>
        <span className="ml-auto flex flex-wrap items-center gap-1">
          <ResultActions result={result} onDismissed={onDismissed} />
        </span>
      </footer>
    </article>
  )
}

function LatestSearch({ search }: { search: KeywordSearch }) {
  const { job, keyword, started_at, results } = search
  useRetryTime(job)
  const [dismissed, setDismissed] = useState<DismissedProject | null>(null)
  if (!job) {
    return <p className="text-muted-foreground text-sm">You have not searched yet.</p>
  }
  return (
    <section className="space-y-3" aria-labelledby="latest-search-heading">
      <h2 id="latest-search-heading" className="font-medium break-words">
        Results for “{keyword}”
      </h2>
      {started_at && (
        <p className="text-muted-foreground text-xs">Searched {formatDateTime(started_at)}</p>
      )}
      {/* One live region for the whole search, so each step and the outcome are announced. */}
      <p role="status" className="text-sm">
        {isActive(job)
          ? progressText(job)
          : job.status === 'COMPLETED'
            ? outcomeText(search)
            : searchFailure(job)}
      </p>
      {job.status === 'FAILED' && needsSignIn(job.error_code) && <SignInAgain />}
      {dismissed && (
        <DismissUndo
          key={dismissed.repositoryId}
          project={dismissed}
          onClose={() => setDismissed(null)}
        />
      )}
      {results.map((result) => (
        <ResultCard key={result.repository_id} result={result} onDismissed={setDismissed} />
      ))}
    </section>
  )
}

/** Search GitHub by keyword: the keyword finds projects, the profile decides which ones fit. */
export function SearchPage() {
  const search = useKeywordSearch()
  const start = useStartKeywordSearch()
  const job = search.data?.job
  // A stalled search does not block a new one: starting replaces it.
  const searching = start.isPending || (isActive(job) && !isStalled(job))

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault()
    const keyword = String(new FormData(event.currentTarget).get('keyword') ?? '').trim()
    if (!searching) start.mutate(keyword)
  }

  return (
    <>
      <Link to="/app" className="text-muted-foreground text-sm hover:underline">
        ← Back to recommendations
      </Link>

      <section className="space-y-3" aria-labelledby="search-heading">
        <h1 id="search-heading" className="text-2xl font-semibold">
          Find projects by keyword
        </h1>
        <p className="text-muted-foreground text-sm">
          The keyword finds projects on GitHub; your profile decides which ones fit and in what
          order. You can also check one project: enter its owner/name or its GitHub address. A
          search does not change your recommendations, but a project you hide here is not
          recommended either. A new search replaces the last one.
        </p>
        <form
          className="flex flex-wrap items-end gap-3"
          aria-label="Search GitHub"
          onSubmit={submit}
        >
          <label className="flex min-w-0 flex-1 flex-col gap-1 text-xs">
            Keyword or project
            <input
              type="search"
              required
              minLength={2}
              maxLength={500}
              name="keyword"
              placeholder="For example: static analysis, or encode/httpx"
              className="bg-background h-8 rounded-md border px-2 text-sm"
            />
          </label>
          <Button type="submit" size="sm" disabled={searching}>
            Search
          </Button>
        </form>
        {start.isError && (
          <p role="alert" className="text-sm">
            {startSearchErrorText(start.error, start.submittedAt)}
          </p>
        )}
        {start.isError && needsSignIn(start.error.code) && <SignInAgain />}
      </section>

      <Loaded
        query={search}
        failed={<p role="alert">Could not load your last search. Please refresh the page.</p>}
      >
        {(data) => <LatestSearch search={data} />}
      </Loaded>
    </>
  )
}

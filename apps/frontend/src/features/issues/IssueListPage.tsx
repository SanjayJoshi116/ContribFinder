import { useEffect } from 'react'
import { Link, useLocation } from 'react-router'

import { FilterSelect, type Option } from '@/components/FilterSelect'
import { Loading } from '@/components/Loading'
import { Pager } from '@/components/Pager'
import { Button } from '@/components/ui/button'
import { useShownSkills } from '@/features/profile/hiding'
import { CONTRIBUTION_TYPE_OPTIONS } from '@/features/recommendations/messages'
import { issueListState } from '@/features/recommendations/navigation'
import { MatchBadge } from '@/features/recommendations/RecommendationCard'
import { IssueEntry } from '@/features/recommendations/RelevantIssues'
import { useListFilters } from '@/lib/listFilters'
import { cn } from '@/lib/utils'

import { ISSUE_FILTER_KEYS, type IssueFilterKey, useIssues } from './api'

const LABEL_OPTIONS: Option[] = [
  { value: 'good_first_issue', label: 'Good first issue' },
  { value: 'help_wanted', label: 'Help wanted' },
]

// Never found in an issue (`MARKUP` in the backend), so the API does not take them.
const MARKUP = ['html', 'css']

/** The relevant issues of all recommended projects, best first, with filters in the address. */
export function IssueListPage() {
  const { filters, filtered, update, clear, goToPage } = useListFilters(ISSUE_FILTER_KEYS)
  const { search } = useLocation()
  const list = useIssues(filters)
  const technologies = useShownSkills()
    .filter(({ skill }) => !MARKUP.includes(skill.slug))
    .map(({ skill }) => ({ value: skill.slug, label: skill.name }))
  const selects: { key: IssueFilterKey; label: string; options: Option[] }[] = [
    { key: 'contribution_type', label: 'Contribution type', options: CONTRIBUTION_TYPE_OPTIONS },
    { key: 'label', label: 'Label', options: LABEL_OPTIONS },
    { key: 'technology', label: 'Technology', options: technologies },
  ]

  // A page past the end (an old link, or fewer issues after a refresh) moves to the first one.
  const page = filters.page ?? 1
  const pastTheEnd = page > 1 && list.isError && list.error.status === 404
  useEffect(() => {
    if (pastTheEnd) goToPage(1)
  }, [pastTheEnd, goToPage])

  // The previous page's or filter's results, kept on screen until the new ones arrive.
  const stale = list.isPlaceholderData
  const results = list.data?.results ?? []

  return (
    <>
      <Link to="/app" className="text-muted-foreground text-sm hover:underline">
        ← Back to recommendations
      </Link>

      <section className="space-y-4" aria-labelledby="issues-heading">
        <div className="space-y-1">
          <h1 id="issues-heading" className="text-2xl font-semibold">
            Issues
          </h1>
          <p className="text-muted-foreground text-xs">
            Open issues that fit you, from all your recommended projects. Up to five per project.
          </p>
        </div>

        <form className="flex flex-wrap items-end gap-3" aria-label="Filter issues">
          {selects.map(({ key, label, options }) => (
            <FilterSelect
              key={key}
              label={label}
              value={filters[key]}
              options={options}
              onChange={(value) => update(key, value)}
            />
          ))}
          {filtered && (
            <Button type="button" variant="ghost" size="sm" onClick={clear}>
              Clear filters
            </Button>
          )}
        </form>

        {list.isPending || pastTheEnd ? (
          <Loading />
        ) : !list.data ? (
          <p role="alert" className="text-sm">
            {list.error?.code === 'validation_error'
              ? 'These filters are not valid. Clear them and try again.'
              : 'Could not load the issues. Please refresh the page.'}
          </p>
        ) : results.length === 0 ? (
          stale ? (
            <Loading />
          ) : filtered ? (
            <p className="text-muted-foreground text-sm">No issue fits these filters.</p>
          ) : (
            <p className="text-muted-foreground text-sm">
              No open issue that fits you was found in your{' '}
              <Link to="/app" className="underline">
                recommended projects
              </Link>
              .
            </p>
          )
        ) : (
          <>
            <ul
              className={cn('space-y-2', stale && 'opacity-60')}
              aria-labelledby="issues-heading"
              aria-busy={stale}
            >
              {results.map((issue) => (
                <IssueEntry
                  key={issue.id}
                  issue={issue}
                  state={issueListState(search)}
                  project={
                    <p className="flex flex-wrap items-center gap-2 text-xs">
                      <Link
                        to={`/app/recommendations/${issue.recommendation.id}`}
                        className="wrap-anywhere hover:underline"
                      >
                        {issue.recommendation.repository_full_name}
                      </Link>
                      <MatchBadge label={issue.recommendation.match_label} />
                    </p>
                  }
                />
              ))}
            </ul>
            <Pager
              label="Issue pages"
              page={page}
              links={list.data}
              disabled={stale}
              onPage={goToPage}
            />
          </>
        )}
      </section>
    </>
  )
}

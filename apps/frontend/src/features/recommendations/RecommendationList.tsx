import { useIsMutating } from '@tanstack/react-query'
import { memo, useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'

import { isWorking } from '@/app/jobTransitions'
import { FilterSelect, type Option } from '@/components/FilterSelect'
import { Loading } from '@/components/Loading'
import { Pager } from '@/components/Pager'
import { Button } from '@/components/ui/button'
import { dismissMutationKey } from '@/features/feedback/api'
import { type DismissedProject, DismissUndo } from '@/features/feedback/RecommendationActions'
import { useDeveloperProfile } from '@/features/profile/api'
import { useShownSkills } from '@/features/profile/hiding'
import { useListFilters } from '@/lib/listFilters'
import { useScrollToHash } from '@/lib/useScrollToHash'
import { cn } from '@/lib/utils'

import { FILTER_KEYS, type FilterKey, useRecommendationStatus, useRecommendations } from './api'
import {
  ACTIVITY_OPTIONS,
  CONTRIBUTION_TYPE_OPTIONS,
  DIFFICULTY_OPTIONS,
  FRAMEWORK_OPTIONS,
  LANGUAGE_OPTIONS,
  MATCH_OPTIONS,
  SIZE_OPTIONS,
  emptyReason,
  isGenerating,
} from './messages'
import { listState } from './navigation'
import { ownFrameworks, ownLanguages, splitOptions } from './ownFilters'
import { RecommendationCard } from './RecommendationCard'

const FILTERS: { key: FilterKey; label: string; options: Option[] }[] = [
  { key: 'language', label: 'Language', options: LANGUAGE_OPTIONS },
  { key: 'framework', label: 'Framework', options: FRAMEWORK_OPTIONS },
  { key: 'activity', label: 'Activity', options: ACTIVITY_OPTIONS },
  { key: 'size', label: 'Size', options: SIZE_OPTIONS },
  { key: 'match', label: 'Match', options: MATCH_OPTIONS },
  { key: 'difficulty', label: 'Issue difficulty', options: DIFFICULTY_OPTIONS },
  { key: 'contribution_type', label: 'Contribution type', options: CONTRIBUTION_TYPE_OPTIONS },
]

/** One API page (the backend's page size). */
const FILTERS_MIN_COUNT = 20

/** Recommended projects with URL-backed filters: a reload or shared link keeps them. */
// memo: a refresh renders the dashboard again at every step of its progress.
export const RecommendationList = memo(function RecommendationList() {
  const { filters, filtered, update, clear, goToPage } = useListFilters(FILTER_KEYS)
  const location = useLocation()
  const navigate = useNavigate()
  // A dismissal from the detail page arrives as navigation state. It is taken once: the state
  // is cleared at once, so a reload or Back does not offer the undo again.
  const arrived = (location.state as { dismissed?: DismissedProject } | null)?.dismissed
  const [dismissed, setDismissed] = useState<DismissedProject | null>(() => arrived ?? null)
  useEffect(() => {
    if (arrived) void navigate(location, { replace: true, state: null })
  }, [arrived, location, navigate])
  const closeUndo = () => setDismissed(null)
  const status = useRecommendationStatus()
  const list = useRecommendations(filters)
  const profile = useDeveloperProfile()
  const ownSkills = useShownSkills()
  const own: Partial<Record<FilterKey, Option[]>> = {
    language: ownLanguages(profile.data?.languages ?? [], ownSkills),
    framework: ownFrameworks(ownSkills),
  }
  useScrollToHash(true) // a skill's link leads here
  const generating = isGenerating(status.data)
  // The header says why a waiting generation waits (or a stalled one stopped).
  const working = isWorking(status.data?.job)
  // Filters earn their place only when there is more than one page to narrow down; an active
  // filter (e.g. from a shared link) always stays visible so it can be cleared.
  const showFilters = filtered || (status.data?.count ?? 0) > FILTERS_MIN_COUNT

  const clearButton = (
    <Button type="button" variant="ghost" size="sm" onClick={clear}>
      Clear filters
    </Button>
  )

  const page = filters.page ?? 1
  // Detail links return here: this page and these filters.
  const back = listState(location.search)
  const results = list.data?.results ?? []
  // A dismissal empties its page at once; only once it is confirmed is the page really empty.
  const dismissing = useIsMutating({ mutationKey: dismissMutationKey }) > 0
  // The previous page's or filter's results, kept on screen until the new ones arrive.
  const stale = list.isPlaceholderData
  // An empty page shows "Loading…" while a dismissal is in flight or old results are shown,
  // not during every background refetch (focus, data versions, generation polling).
  const settling = dismissing || stale

  // A page that no longer exists (dismissals or a regeneration shrank the list, an old link)
  // moves to one that does: past the end → page 1 (the 404 does not say which page is last);
  // emptied by confirmed dismissals with earlier pages → the previous page. Moving off an
  // emptied page also waits for a refetch under way: after a dismissal the list is refetched,
  // and that may still fill it.
  let recoverTo: number | null = null
  if (page > 1) {
    if (list.isError && list.error.status === 404) recoverTo = 1
    else if (
      list.isSuccess &&
      !settling &&
      !list.isFetching &&
      results.length === 0 &&
      list.data.previous
    )
      recoverTo = page - 1
  }
  useEffect(() => {
    if (recoverTo !== null) goToPage(recoverTo)
  }, [recoverTo, goToPage])

  return (
    <section className="space-y-4" aria-labelledby="recommendations-heading">
      <div className="space-y-1">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 id="recommendations-heading" tabIndex={-1} className="font-medium">
            Recommended projects
          </h2>
          <div className="flex flex-wrap gap-x-4 text-sm">
            <Link to="/app/search" className="underline-offset-2 hover:underline">
              Find projects by keyword
            </Link>
            <Link to="/app/saved" className="underline-offset-2 hover:underline">
              Saved and hidden projects
            </Link>
          </div>
        </div>
        <p className="text-muted-foreground text-xs">
          Ranked by how well each project fits your evidence. Labels summarize the fit; the reasons
          show what it is based on.
        </p>
      </div>

      {showFilters && (
        <form
          className="flex flex-wrap items-end gap-3"
          aria-label="Filter recommendations"
          onSubmit={(event) => {
            event.preventDefault()
            update('q', String(new FormData(event.currentTarget).get('q') ?? '').trim())
          }}
        >
          <label className="flex flex-col gap-1 text-xs">
            Search your matches
            <input
              // Follows the URL: Clear filters and Back reset what was typed.
              key={filters.q ?? ''}
              type="search"
              name="q"
              maxLength={100}
              defaultValue={filters.q ?? ''}
              placeholder="Name, description or topic"
              className="bg-background h-8 rounded-md border px-2 text-sm"
            />
          </label>
          <Button type="submit" variant="outline" size="sm">
            Search
          </Button>
          {FILTERS.map(({ key, label, options: common }) => {
            const split = splitOptions(own[key] ?? [], common)
            return (
              <FilterSelect
                key={key}
                label={label}
                value={filters[key]}
                own={split.own}
                options={split.more}
                onChange={(value) => update(key, value)}
              />
            )
          })}
          {filtered && clearButton}
        </form>
      )}

      {dismissed && (
        <DismissUndo key={dismissed.repositoryId} project={dismissed} onClose={closeUndo} />
      )}

      {working && (
        <p role="status" className="text-muted-foreground text-sm">
          Preparing your recommendations…
        </p>
      )}

      {list.isPending || recoverTo !== null ? (
        <Loading />
      ) : !list.data ? (
        list.error?.code === 'validation_error' ? (
          <div className="flex flex-wrap items-center gap-2">
            <p role="alert" className="text-sm">
              These filters are not valid. Clear them and try again.
            </p>
            {clearButton}
          </div>
        ) : (
          <p role="alert" className="text-sm">
            Could not load recommendations. Please refresh the page.
          </p>
        )
      ) : results.length === 0 ? (
        generating ? null : settling ? (
          <Loading />
        ) : (
          <p className="text-muted-foreground text-sm">
            {emptyReason(status.data, filtered, !!filters.q)}
          </p>
        )
      ) : (
        <>
          <div className={cn('space-y-3', stale && 'opacity-60')} aria-busy={stale}>
            {results.map((recommendation) => (
              <RecommendationCard
                key={recommendation.id}
                recommendation={recommendation}
                onDismissed={setDismissed}
                back={back}
              />
            ))}
          </div>
          <Pager
            label="Recommendation pages"
            page={page}
            links={list.data}
            disabled={stale}
            onPage={goToPage}
          />
        </>
      )}
    </section>
  )
})

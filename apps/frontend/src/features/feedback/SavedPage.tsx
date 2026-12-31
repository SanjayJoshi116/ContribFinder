import { Link } from 'react-router'

import type { DismissedRepository, DismissReason, SavedRepository } from '@/api/types'
import { ConfirmButton } from '@/components/ConfirmButton'
import { ExternalLink } from '@/components/ExternalLink'
import { Loaded } from '@/components/Loaded'
import { Button } from '@/components/ui/button'
import { IssueLinks } from '@/features/recommendations/IssueLinks'
import { ACTIVITY_TEXT } from '@/features/recommendations/messages'
import { MatchBadge, PastContribution } from '@/features/recommendations/RecommendationCard'
import { countOf, formatDate } from '@/lib/format'

import {
  recordFeedback,
  useDismissed,
  useDismissReason,
  useRestore,
  useSaved,
  useUnsaveRepository,
} from './api'
import { DISMISS_REASON_TEXT, DISMISS_REASONS, FAILED_TEXT, NOT_RECOMMENDED_TEXT } from './messages'
import { Failed } from './RecommendationActions'

/** No link while another project has the name: the stored address opens that one. */
function ProjectLink({
  repository,
  onOpen,
}: {
  repository: SavedRepository['repository']
  onOpen?: () => void
}) {
  if (!repository.html_url) return <span>Renamed or deleted on GitHub</span>
  return (
    <ExternalLink
      href={repository.html_url}
      className="text-foreground underline-offset-2 hover:underline"
      onOpen={onOpen}
    >
      Open on GitHub
    </ExternalLink>
  )
}

function SavedEntry({ entry }: { entry: SavedRepository }) {
  const unsave = useUnsaveRepository()
  const { repository, recommendation, not_recommended_reason: why } = entry
  const match = recommendation ?? entry.match
  const headingId = `saved-${entry.repository_id}`
  return (
    <article aria-labelledby={headingId} className="space-y-2 rounded-md border p-4">
      <header className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h2 id={headingId} className="font-medium break-words">
            {recommendation ? (
              <Link to={`/app/recommendations/${recommendation.id}`} className="hover:underline">
                {repository.full_name}
              </Link>
            ) : (
              repository.full_name
            )}
          </h2>
          <p className="text-muted-foreground text-xs">Saved {formatDate(entry.saved_at)}</p>
          {entry.contributed && <PastContribution />}
        </div>
        {match && <MatchBadge label={match.match_label} />}
      </header>
      {repository.description && <p className="text-sm">{repository.description}</p>}
      {match?.reasons[0] && (
        <p className="text-muted-foreground text-sm">{match.reasons[0].text}</p>
      )}
      {why && <p className="text-muted-foreground text-sm">{NOT_RECOMMENDED_TEXT[why]}</p>}
      {entry.match && <IssueLinks issues={entry.match.issues} />}
      <footer className="text-muted-foreground flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
        {entry.activity_label && <span>{ACTIVITY_TEXT[entry.activity_label]}</span>}
        {recommendation && recommendation.relevant_issue_count > 0 && (
          <Link
            to={`/app/recommendations/${recommendation.id}#relevant-issues`}
            className="text-foreground underline-offset-2 hover:underline"
          >
            {countOf(recommendation.relevant_issue_count, 'relevant issue')}
          </Link>
        )}
        <ProjectLink
          repository={repository}
          onOpen={() => recommendation && recordFeedback(recommendation.id, 'opened_repository')}
        />
        {recommendation ? (
          <Button
            variant="outline"
            size="sm"
            className="ml-auto"
            disabled={unsave.isPending}
            onClick={() => unsave.mutate(entry.repository_id)}
          >
            Remove
          </Button>
        ) : (
          // Only a recommendation or a search result can be saved: this may not come back.
          <ConfirmButton
            trigger="Remove"
            title={`Remove ${repository.full_name}?`}
            description="It is not in your current recommendations, so you may not be able to save it again."
            confirm="Remove project"
            variant="outline"
            className="ml-auto"
            disabled={unsave.isPending}
            onConfirm={() => unsave.mutate(entry.repository_id)}
          />
        )}
        {unsave.isError && <Failed>{FAILED_TEXT.remove}</Failed>}
      </footer>
    </article>
  )
}

function HiddenEntry({ entry }: { entry: DismissedRepository }) {
  const restore = useRestore()
  const explain = useDismissReason()
  const { repository } = entry
  // The choice shows at once; the entry has it when the list was fetched again.
  const reason = explain.isPending ? explain.variables.reason : (entry.reason ?? '')
  return (
    <li className="flex flex-wrap items-center justify-between gap-2 border-b py-2 text-sm last:border-0">
      <div className="min-w-0 flex-1 space-y-1">
        <p className="font-medium break-words">{repository.full_name}</p>
        {repository.description && <p className="break-words">{repository.description}</p>}
        <div className="text-muted-foreground flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
          <span>Hidden {formatDate(entry.dismissed_at)}</span>
          <ProjectLink repository={repository} />
          {/* Never disabled: that would take the focus from someone using the arrow keys. */}
          <select
            aria-label={`Reason for hiding ${repository.full_name}`}
            className="bg-background h-7 rounded-md border px-1"
            value={reason}
            onChange={(event) =>
              explain.mutate({
                repositoryId: entry.repository_id,
                reason: event.target.value as DismissReason,
              })
            }
          >
            <option value="" disabled>
              No reason given
            </option>
            {DISMISS_REASONS.map((value) => (
              <option key={value} value={value}>
                {DISMISS_REASON_TEXT[value]}
              </option>
            ))}
          </select>
          {explain.isError && <Failed>{FAILED_TEXT.reason}</Failed>}
        </div>
      </div>
      <Button
        variant="outline"
        size="sm"
        disabled={restore.isPending}
        onClick={() => restore.mutate(entry.repository_id)}
      >
        Restore
      </Button>
      {restore.isError && <Failed>{FAILED_TEXT.restore}</Failed>}
    </li>
  )
}

/** Loads the next page of a list; shown only while there is one. */
function ShowMore({
  list,
}: {
  list: ReturnType<typeof useSaved> | ReturnType<typeof useDismissed>
}) {
  if (!list.hasNextPage) return null
  return (
    <div className="flex items-center gap-2">
      <Button
        variant="outline"
        size="sm"
        disabled={list.isFetchingNextPage}
        onClick={() => void list.fetchNextPage()}
      >
        Show more
      </Button>
      {list.isFetchNextPageError && !list.isFetchingNextPage && <Failed>{FAILED_TEXT.more}</Failed>}
    </div>
  )
}

/** Saved projects (kept even when no longer recommended) and hidden projects. */
export function SavedPage() {
  const saved = useSaved()
  const dismissed = useDismissed()

  return (
    <>
      <Link to="/app" className="text-muted-foreground text-sm hover:underline">
        ← Back to recommendations
      </Link>

      <section className="space-y-3" aria-labelledby="saved-heading">
        <h1 id="saved-heading" className="text-2xl font-semibold">
          Saved projects
        </h1>
        <Loaded
          query={saved}
          failed={<p role="alert">Could not load your saved projects. Please refresh the page.</p>}
        >
          {(data) => {
            const entries = data.pages.flatMap((page) => page.results)
            return entries.length === 0 ? (
              <p className="text-muted-foreground text-sm">
                Nothing saved yet. Use Save on a recommendation to keep it here.
              </p>
            ) : (
              <>
                <div className="space-y-3">
                  {entries.map((entry) => (
                    <SavedEntry key={entry.repository_id} entry={entry} />
                  ))}
                </div>
                <ShowMore list={saved} />
              </>
            )
          }}
        </Loaded>
      </section>

      <section className="space-y-3" aria-labelledby="hidden-heading">
        <h2 id="hidden-heading" className="font-medium">
          Hidden projects
        </h2>
        <p className="text-muted-foreground text-xs">
          Projects you hid are never recommended again. Restore one to let it be recommended again
          if it still fits.
        </p>
        <Loaded
          query={dismissed}
          failed={<p role="alert">Could not load your hidden projects. Please refresh the page.</p>}
        >
          {(data) => {
            const entries = data.pages.flatMap((page) => page.results)
            return entries.length === 0 ? (
              <p className="text-muted-foreground text-sm">No hidden projects.</p>
            ) : (
              <>
                <ul aria-label="Hidden projects">
                  {entries.map((entry) => (
                    <HiddenEntry key={entry.repository_id} entry={entry} />
                  ))}
                </ul>
                <ShowMore list={dismissed} />
              </>
            )
          }}
        </Loaded>
      </section>
    </>
  )
}

import { memo, useState } from 'react'

import type { Repository } from '@/api/types'
import { ExternalLink } from '@/components/ExternalLink'
import { Button } from '@/components/ui/button'

import { useLeaveOutRepositories } from './api'

// memo: a refresh renders the dashboard again at every step of its progress.
export const RepositoryList = memo(function RepositoryList({
  repositories,
}: {
  repositories: readonly Repository[]
}) {
  // While choosing: the ids left out in the draft.
  const [draft, setDraft] = useState<ReadonlySet<number> | null>(null)
  const [hasChosen, setHasChosen] = useState(false)
  const save = useLeaveOutRepositories()

  if (repositories.length === 0) {
    return <p className="text-muted-foreground text-sm">No public repositories found.</p>
  }
  const own = repositories.filter((repo) => !repo.is_fork)
  const changed = own.filter((repo) => draft?.has(repo.id) === repo.counts_for_profile)

  const open = () => {
    save.reset()
    setHasChosen(true)
    setDraft(new Set(own.filter((repo) => !repo.counts_for_profile).map((repo) => repo.id)))
  }
  const toggle = (id: number) => {
    const next = new Set(draft)
    if (!next.delete(id)) next.add(id)
    setDraft(next)
  }

  return (
    <div className="space-y-3">
      {draft ? (
        <div className="space-y-2">
          <p className="text-muted-foreground text-sm">
            Checked repositories count for your profile. Saving updates your profile and
            recommendations.
          </p>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              disabled={changed.length === 0 || save.isPending}
              onClick={() =>
                save.mutate(
                  own.filter((repo) => draft.has(repo.id)).map((repo) => repo.id),
                  { onSuccess: () => setDraft(null) },
                )
              }
            >
              Save
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={save.isPending}
              onClick={() => setDraft(null)}
            >
              Cancel
            </Button>
            {save.isError && (
              <span role="alert" className="text-destructive text-sm">
                Could not save your choice. Please try again.
              </span>
            )}
          </div>
        </div>
      ) : (
        own.length > 0 && (
          // Focus returns here after Save and Cancel, never on the first render.
          <Button variant="outline" size="sm" autoFocus={hasChosen} onClick={open}>
            Choose repositories
          </Button>
        )
      )}
      <ul className="divide-y rounded-lg border" aria-label="Repositories">
        {repositories.map((repo) => (
          <li key={repo.id} className="flex gap-3 p-4">
            {draft && !repo.is_fork && (
              <input
                type="checkbox"
                className="mt-1 size-4 shrink-0"
                aria-label={`Count ${repo.full_name} for my profile`}
                autoFocus={repo.id === own[0]?.id}
                checked={!draft.has(repo.id)}
                disabled={save.isPending}
                onChange={() => toggle(repo.id)}
              />
            )}
            <div className="min-w-0 space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <ExternalLink href={repo.html_url} className="font-medium hover:underline">
                  {repo.full_name}
                </ExternalLink>
                {repo.is_fork && <Badge>fork</Badge>}
                {repo.is_archived && <Badge>archived</Badge>}
                {!repo.is_fork && !repo.counts_for_profile && (
                  <Badge>left out of your profile</Badge>
                )}
              </div>
              {repo.description && (
                <p className="text-muted-foreground text-sm">{repo.description}</p>
              )}
              <div className="text-muted-foreground flex flex-wrap gap-x-3 gap-y-1 text-xs">
                {repo.primary_language && <span>{repo.primary_language}</span>}
                <span>★ {repo.stars}</span>
                {repo.topics.map((topic) => (
                  <span key={topic} className="bg-secondary rounded px-1.5 py-0.5">
                    {topic}
                  </span>
                ))}
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
})

function Badge({ children }: { children: string }) {
  return (
    <span className="text-muted-foreground rounded border px-1.5 py-0.5 text-xs">{children}</span>
  )
}

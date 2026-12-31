import { memo } from 'react'

import type { Repository } from '@/api/types'
import { ExternalLink } from '@/components/ExternalLink'

import { useLeaveOutRepositories } from './api'
import { Badge, ChoiceList, LEFT_OUT } from './ChoiceList'

const isOwnWork = (repo: Repository) => !repo.is_fork

// memo: a refresh renders the dashboard again at every step of its progress.
export const RepositoryList = memo(function RepositoryList({
  repositories,
}: {
  repositories: readonly Repository[]
}) {
  const save = useLeaveOutRepositories()

  if (repositories.length === 0) {
    return <p className="text-muted-foreground text-sm">No public repositories found.</p>
  }
  return (
    <ChoiceList
      items={repositories}
      isChoosable={isOwnWork}
      save={save}
      listName="Repositories"
      chooseLabel="Choose repositories"
      hint="Checked repositories count for your profile. Saving updates your profile and recommendations."
    >
      {(repo) => (
        <>
          <div className="flex flex-wrap items-center gap-2">
            <ExternalLink href={repo.html_url} className="font-medium hover:underline">
              {repo.full_name}
            </ExternalLink>
            {repo.is_fork && <Badge>fork</Badge>}
            {repo.is_archived && <Badge>archived</Badge>}
            {!repo.is_fork && !repo.counts_for_profile && <Badge>{LEFT_OUT}</Badge>}
          </div>
          {repo.description && <p className="text-muted-foreground text-sm">{repo.description}</p>}
          <div className="text-muted-foreground flex flex-wrap gap-x-3 gap-y-1 text-xs">
            {repo.primary_language && <span>{repo.primary_language}</span>}
            <span>★ {repo.stars}</span>
            {repo.topics.map((topic) => (
              <span
                key={topic}
                className="bg-secondary text-secondary-foreground rounded px-1.5 py-0.5"
              >
                {topic}
              </span>
            ))}
          </div>
        </>
      )}
    </ChoiceList>
  )
})

import { memo } from 'react'

import type { Contribution } from '@/api/types'
import { ExternalLink } from '@/components/ExternalLink'
import { countOf } from '@/lib/format'

import { useLeaveOutContributions } from './api'
import { Badge, ChoiceList, LEFT_OUT } from './ChoiceList'

function contributionText({ merged_pr_count: merged, push_count: pushes }: Contribution): string {
  const parts: string[] = []
  if (merged) parts.push(countOf(merged, 'merged pull request'))
  if (pushes) parts.push(`${pushes} ${pushes === 1 ? 'push' : 'pushes'}`)
  return parts.join(' · ')
}

/** The projects the user contributed to, with the choice which of them count. */
export const ContributionList = memo(function ContributionList({
  projects,
}: {
  projects: readonly Contribution[]
}) {
  const save = useLeaveOutContributions()
  return (
    <ChoiceList
      items={projects}
      save={save}
      listName="Contributed projects"
      chooseLabel="Choose contributed projects"
      hint="Checked projects count for your profile. Saving updates your profile and recommendations."
    >
      {(project) => (
        <>
          <div className="flex flex-wrap items-center gap-2">
            <ExternalLink href={project.html_url} className="font-medium hover:underline">
              {project.full_name}
            </ExternalLink>
            {!project.counts_for_profile && <Badge>{LEFT_OUT}</Badge>}
          </div>
          {project.description && (
            <p className="text-muted-foreground text-sm">{project.description}</p>
          )}
          <p className="text-muted-foreground text-xs">{contributionText(project)}</p>
        </>
      )}
    </ChoiceList>
  )
})

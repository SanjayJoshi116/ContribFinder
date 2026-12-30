import { useQuery } from '@tanstack/react-query'

import { ApiError, apiFetch } from '@/api/client'
import type { IssueDetail, IssuePage } from '@/api/types'
import { filterPath, type ListFilters } from '@/lib/listFilters'

// Under ['profile'], so delete-data removes it; the `recommendations` data version
// refetches it (src/app/dataVersions.ts).
export const issueKey = (id: number) => ['profile', 'issues', id] as const

export function useIssue(id: number) {
  return useQuery<IssueDetail, ApiError>({
    queryKey: issueKey(id),
    queryFn: ({ signal }) => apiFetch<IssueDetail>(`/issues/${id}`, { signal }),
  })
}

export const ISSUE_FILTER_KEYS = ['contribution_type', 'label', 'technology'] as const
export type IssueFilterKey = (typeof ISSUE_FILTER_KEYS)[number]
export type IssueFilters = ListFilters<IssueFilterKey>

export function useIssues(filters: IssueFilters) {
  const path = filterPath('/issues', ISSUE_FILTER_KEYS, filters)
  return useQuery<IssuePage, ApiError>({
    queryKey: ['profile', 'issues', 'list', path],
    queryFn: ({ signal }) => apiFetch<IssuePage>(path, { signal }),
    placeholderData: (previous) => previous,
  })
}

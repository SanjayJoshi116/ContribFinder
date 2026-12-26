import { useQuery } from '@tanstack/react-query'

import { ApiError, apiFetch } from '@/api/client'
import type { IssueDetail } from '@/api/types'

// Under ['profile'], so delete-data removes it; the `recommendations` data version
// refetches it (src/app/dataVersions.ts).
export const issueKey = (id: number) => ['profile', 'issues', id] as const

export function useIssue(id: number) {
  return useQuery<IssueDetail, ApiError>({
    queryKey: issueKey(id),
    queryFn: ({ signal }) => apiFetch<IssueDetail>(`/issues/${id}`, { signal }),
  })
}

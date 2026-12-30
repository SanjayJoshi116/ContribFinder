import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError, apiFetch } from '@/api/client'
import type { KeywordSearch, SyncJob } from '@/api/types'
import { isActive } from '@/app/jobTransitions'

// Under ['jobs'], so delete-data removes it. It holds the results too: they change only with
// the job, so no data version covers them.
const keywordSearchKey = ['jobs', 'keyword-search'] as const
const SEARCH_POLL_INTERVAL_MS = 2000

/** The latest keyword search with its results. Polls while it runs. */
export function useKeywordSearch() {
  return useQuery<KeywordSearch, ApiError>({
    queryKey: keywordSearchKey,
    queryFn: ({ signal }) => apiFetch<KeywordSearch>('/keyword-search', { signal }),
    staleTime: 0,
    refetchInterval: (query) => (isActive(query.state.data?.job) ? SEARCH_POLL_INTERVAL_MS : false),
  })
}

export function useStartKeywordSearch() {
  const queryClient = useQueryClient()
  return useMutation<SyncJob, ApiError, string>({
    mutationFn: (keyword) =>
      apiFetch<SyncJob>('/keyword-search', { method: 'POST', json: { keyword } }),
    onSuccess: async (job, keyword) => {
      // An answer from before the start would show the previous search and stop the polling.
      await queryClient.cancelQueries({ queryKey: keywordSearchKey })
      queryClient.setQueryData<KeywordSearch>(keywordSearchKey, {
        job,
        keyword,
        started_at: job.created_at,
        analyzed_count: 0,
        left_out_count: 0,
        unchecked_count: 0,
        incomplete: false,
        outcome: null,
        results: [],
      })
    },
  })
}

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError, apiFetch } from '@/api/client'
import type { GitHubProfile, RepositoryPage, SyncJob, SyncStatus } from '@/api/types'
import { refreshDataVersions } from '@/app/dataVersions'
import { fetchStatusAndRefresh, isActive, pollInterval } from '@/app/jobTransitions'

// Not under ['jobs']: a finished sync invalidates that prefix and must not invalidate itself.
export const syncStatusKey = ['sync', 'status'] as const
export const githubProfileKey = ['profile', 'github'] as const
export const repositoriesKey = ['profile', 'repositories'] as const

export const POLL_INTERVAL_MS = 2000

/** Latest sync, latest analysis on its own and last successful sync. Polls while one of the jobs
 * is in progress; a newly finished one asks for the data versions (which refetch the areas it changed) and the
 * discovery and generation statuses (['jobs']), since it starts a new discovery run. */
export function useSyncStatus() {
  const queryClient = useQueryClient()
  return useQuery<SyncStatus, ApiError>({
    queryKey: syncStatusKey,
    queryFn: ({ signal }) =>
      fetchStatusAndRefresh<SyncStatus>(queryClient, syncStatusKey, '/sync/status', signal, () =>
        Promise.all([
          refreshDataVersions(queryClient),
          queryClient.invalidateQueries({ queryKey: ['jobs'] }),
        ]),
      ),
    staleTime: 0,
    refetchInterval: ({ state: { data } }) =>
      pollInterval(isActive(data?.job) || isActive(data?.analysis), POLL_INTERVAL_MS),
    refetchIntervalInBackground: true,
  })
}

export function useStartSync() {
  const queryClient = useQueryClient()
  return useMutation<SyncJob, ApiError>({
    mutationFn: () => apiFetch<SyncJob>('/profile/sync', { method: 'POST' }),
    onSuccess: async (job) => {
      // A status fetch from before the start would answer with the previous job and stop the
      // polling (APP-4); cancelled, it restores the cached status, which the job replaces.
      await queryClient.cancelQueries({ queryKey: syncStatusKey })
      queryClient.setQueryData<SyncStatus>(syncStatusKey, (previous) => ({
        job,
        analysis: previous?.analysis ?? null,
        last_synced_at: previous?.last_synced_at ?? null,
        coverage: previous?.coverage ?? null,
      }))
    },
  })
}

export function useGitHubProfile(enabled = true) {
  return useQuery<GitHubProfile, ApiError>({
    queryKey: githubProfileKey,
    queryFn: ({ signal }) => apiFetch<GitHubProfile>('/profile/github', { signal }),
    enabled,
  })
}

const REPOSITORY_PAGE_SIZE = 100

/** All synced repositories as one page: follows `next` until it is null, so every
 * repository shows whatever the per-sync cap (the default cap fits in one request). The
 * result keeps the first page's `count`. */
export function useRepositories(enabled = true) {
  return useQuery<RepositoryPage, ApiError>({
    queryKey: repositoriesKey,
    queryFn: async ({ signal }) => {
      const path = '/profile/repositories'
      const first = await apiFetch<RepositoryPage>(`${path}?page_size=${REPOSITORY_PAGE_SIZE}`, {
        signal,
      })
      const results = [...first.results]
      let next = first.next
      while (next) {
        // The link's own query, whatever it carries (page, page size).
        const more = await apiFetch<RepositoryPage>(
          path + new URL(next, window.location.origin).search,
          { signal },
        )
        results.push(...more.results)
        next = more.next
      }
      return { ...first, next: null, results }
    },
    enabled,
  })
}

/** Replaces the set of own repositories that do not count for the profile. */
export function useLeaveOutRepositories() {
  const queryClient = useQueryClient()
  return useMutation<unknown, ApiError, number[]>({
    mutationFn: (ids) =>
      apiFetch('/profile/repositories/excluded', { method: 'PUT', json: { repository_ids: ids } }),
    onSuccess: async (_data, ids) => {
      // A list fetched before the save would bring the old marks back.
      await queryClient.cancelQueries({ queryKey: repositoriesKey })
      queryClient.setQueryData<RepositoryPage>(
        repositoriesKey,
        (page) =>
          page && {
            ...page,
            results: page.results.map((repo) => ({
              ...repo,
              counts_for_profile: !ids.includes(repo.id),
            })),
          },
      )
      // The save started an analysis: the status follows it to its end.
      void queryClient.invalidateQueries({ queryKey: syncStatusKey })
    },
    onError: (error) => {
      // Refused: a running sync dropped a repository the list still shows.
      if (error.status === 400) void queryClient.invalidateQueries({ queryKey: repositoriesKey })
    },
  })
}

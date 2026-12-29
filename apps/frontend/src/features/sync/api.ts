import { type QueryKey, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError, apiFetch } from '@/api/client'
import type {
  ContributionPage,
  GitHubProfile,
  RepositoryPage,
  SyncJob,
  SyncStatus,
} from '@/api/types'
import { refreshDataVersions } from '@/app/dataVersions'
import { patchQuery } from '@/app/patchQuery'
import { fetchStatusAndRefresh, isActive, pollInterval } from '@/app/jobTransitions'

// Not under ['jobs']: a finished sync invalidates that prefix and must not invalidate itself.
export const syncStatusKey = ['sync', 'status'] as const
export const githubProfileKey = ['profile', 'github'] as const
export const repositoriesKey = ['profile', 'repositories'] as const
export const contributionsKey = ['profile', 'contributions'] as const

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

const LIST_PAGE_SIZE = 100

/** A whole list as one page: follows `next` until it is null, so every item shows whatever the
 * per-sync cap (the default cap fits in one request). The result keeps the first page's `count`. */
async function fetchAll<P extends { next?: string | null; results: readonly unknown[] }>(
  path: string,
  signal: AbortSignal,
): Promise<P> {
  const first = await apiFetch<P>(`${path}?page_size=${LIST_PAGE_SIZE}`, { signal })
  const results = [...first.results]
  let next = first.next
  while (next) {
    // The link's own query, whatever it carries (page, page size).
    const more = await apiFetch<P>(path + new URL(next, window.location.origin).search, { signal })
    results.push(...more.results)
    next = more.next
  }
  return { ...first, next: null, results }
}

/** All synced repositories as one page. */
export function useRepositories(enabled = true) {
  return useQuery<RepositoryPage, ApiError>({
    queryKey: repositoriesKey,
    queryFn: ({ signal }) => fetchAll<RepositoryPage>('/profile/repositories', signal),
    enabled,
  })
}

/** All projects the user contributed to as one page. */
export function useContributions(enabled = true) {
  return useQuery<ContributionPage, ApiError>({
    queryKey: contributionsKey,
    queryFn: ({ signal }) => fetchAll<ContributionPage>('/profile/contributions', signal),
    enabled,
  })
}

interface ChoicePage {
  results: { id: number; counts_for_profile: boolean }[]
}

/** Replaces the set of projects in one list that do not count for the profile. */
function useLeaveOut(listKey: QueryKey, path: string) {
  const queryClient = useQueryClient()
  return useMutation<unknown, ApiError, number[]>({
    mutationFn: (ids) => apiFetch(path, { method: 'PUT', json: { repository_ids: ids } }),
    onSuccess: async (_data, ids) => {
      const interrupted = await patchQuery<ChoicePage>(queryClient, listKey, (page) => ({
        ...page,
        results: page.results.map((project) => ({
          ...project,
          counts_for_profile: !ids.includes(project.id),
        })),
      }))
      if (interrupted) void queryClient.invalidateQueries({ queryKey: listKey })
      // The save started an analysis: the status follows it to its end.
      void queryClient.invalidateQueries({ queryKey: syncStatusKey })
    },
    onError: (error) => {
      // Refused: a running sync dropped a project the list still shows.
      if (error.status === 400) void queryClient.invalidateQueries({ queryKey: listKey })
    },
  })
}

export const useLeaveOutRepositories = () =>
  useLeaveOut(repositoriesKey, '/profile/repositories/excluded')

export const useLeaveOutContributions = () =>
  useLeaveOut(contributionsKey, '/profile/contributions/excluded')

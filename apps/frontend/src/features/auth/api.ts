import { useIsMutating, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useOutletContext } from 'react-router'

import { ApiError, apiFetch } from '@/api/client'
import type { DisconnectResult, Me } from '@/api/types'
import { dataVersionsKey } from '@/app/dataVersions'
import {
  ENDS_SESSION_META_KEY,
  RENEWS_SESSION_META_KEY,
  leaveSignedIn,
  meQueryKey,
} from '@/app/session'

export { ENDS_SESSION_META_KEY, meQueryKey }

const endsSessionMeta = { [ENDS_SESSION_META_KEY]: true }

/** Prefix of every account action (log out, sign out other devices, disconnect, delete data,
 * delete account): one runs at a time (`useAccountActionPending`). */
export const accountMutationKey = ['account'] as const

export function useMe() {
  return useQuery<Me, ApiError>({
    queryKey: meQueryKey,
    queryFn: ({ signal }) => apiFetch<Me>('/auth/me', { signal }),
    staleTime: 60_000,
  })
}

/** The signed-in identity, for pages under `RequireAuth`: it renders them only with the
 * identity and passes it as outlet context (`SignedInLayout` passes it on), so it is always
 * defined there (ROUTE-8). */
export function useSignedInUser(): Me {
  return useOutletContext<Me>()
}

/** The navigation of the account actions lives in the hooks: per-call callbacks are skipped
 * once the page that started the action unmounts. */
function useReplace() {
  const navigate = useNavigate()
  return async (path: string) => {
    await navigate(path, { replace: true })
  }
}

interface SignOut {
  /** Its part of the mutation key, under `accountMutationKey`. */
  name: string
  path: string
  method?: 'POST' | 'DELETE'
}

function useSignOutMutation<T>({ name, path, method = 'POST' }: SignOut) {
  const queryClient = useQueryClient()
  const replace = useReplace()
  return useMutation<T, ApiError>({
    mutationKey: [...accountMutationKey, name],
    mutationFn: () => apiFetch<T>(path, { method }),
    meta: endsSessionMeta,
    onSuccess: () => leaveSignedIn(queryClient, replace, '/'),
  })
}

export function useLogout() {
  return useSignOutMutation<void>({ name: 'logout', path: '/auth/logout' })
}

/** Ends every other session. This one gets a new cookie, so a request in flight with the old one
 * answers 401: those are ignored (the meta key) and everything shown is asked for again. That
 * answer also deletes the session cookie, the new one included, so whatever is still in flight is
 * aborted first; every query passes its `signal` for this. */
export function useLogoutOthers() {
  const queryClient = useQueryClient()
  return useMutation<void, ApiError>({
    mutationKey: [...accountMutationKey, 'logout-others'],
    mutationFn: () => apiFetch<void>('/auth/logout-others', { method: 'POST' }),
    meta: { ...endsSessionMeta, [RENEWS_SESSION_META_KEY]: true },
    onSuccess: async () => {
      await queryClient.cancelQueries()
      void queryClient.invalidateQueries()
    },
  })
}

export function useDisconnectGitHub() {
  return useSignOutMutation<DisconnectResult>({
    name: 'disconnect',
    path: '/auth/github/disconnect',
  })
}

/** Deletes GitHub-derived data; the account and connection stay, so the user starts over at
 * onboarding. */
export function useDeleteGitHubData() {
  const queryClient = useQueryClient()
  const replace = useReplace()
  return useMutation<void, ApiError>({
    mutationKey: [...accountMutationKey, 'delete-data'],
    mutationFn: () => apiFetch<void>('/profile/github-data', { method: 'DELETE' }),
    onSuccess: async () => {
      const deleted = [{ queryKey: ['profile'] }, { queryKey: ['jobs'] }]
      await Promise.all(deleted.map((filters) => queryClient.cancelQueries(filters)))
      // The cached sync status still has a last sync, which would send onboarding back to the
      // dashboard. Nothing on the account page observes it.
      queryClient.removeQueries({ queryKey: ['sync', 'status'] })
      await queryClient.invalidateQueries({ queryKey: meQueryKey })
      await replace('/onboarding')
      // No page observes them any more.
      for (const filters of deleted) queryClient.removeQueries(filters)
      // Reset, not removed: the signed-in layout still observes it. Its data goes undefined,
      // so useDataVersions forgets the last value and the refetch refetches nothing (U-7).
      void queryClient.resetQueries({ queryKey: dataVersionsKey })
    },
  })
}

/** Deletes the account and everything in it; the session ends. */
export function useDeleteAccount() {
  return useSignOutMutation<void>({
    name: 'delete-account',
    path: '/auth/account',
    method: 'DELETE',
  })
}

/** Whether an account action is in progress: every other one waits. */
export function useAccountActionPending(): boolean {
  return useIsMutating({ mutationKey: accountMutationKey }) > 0
}

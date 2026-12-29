import type { QueryClient, QueryKey } from '@tanstack/react-query'

/** Changes a cached answer after a save. A fetch from before the save is cancelled, since it would
 * bring the old values back. True when there was one: it may have been fetching something else
 * that changed, so the caller fetches again once the save is done. */
export async function patchQuery<T>(
  queryClient: QueryClient,
  queryKey: QueryKey,
  patch: (data: T) => T,
): Promise<boolean> {
  const interrupted = queryClient.isFetching({ queryKey }) > 0
  await queryClient.cancelQueries({ queryKey })
  queryClient.setQueryData<T>(queryKey, (data) => data && patch(data))
  return interrupted
}

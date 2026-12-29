import { QueryClient } from '@tanstack/react-query'
import { expect, it } from 'vitest'

import { patchQuery } from './patchQuery'

it('says whether it interrupted a fetch', async () => {
  const queryClient = new QueryClient()
  const queryKey = ['list']
  const add = (n: number) => patchQuery<number[]>(queryClient, queryKey, (list) => [...list, n])
  queryClient.setQueryData(queryKey, [1])
  expect(await add(2)).toBe(false)

  const fetching = queryClient
    .fetchQuery({ queryKey, queryFn: () => new Promise<number[]>(() => {}) })
    .catch(() => undefined)
  expect(await add(3)).toBe(true)
  await fetching
  expect(queryClient.getQueryData(queryKey)).toEqual([1, 2, 3])
})

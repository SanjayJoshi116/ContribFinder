import { useCallback } from 'react'
import { useSearchParams } from 'react-router'

export type ListFilters<Key extends string> = Partial<Record<Key, string>> & { page?: number }

/** `base?...` with filters in the order of `keys`; empty values and page 1 are left out. */
export function filterPath<Key extends string>(
  base: string,
  keys: readonly Key[],
  filters: ListFilters<Key>,
): string {
  const params = new URLSearchParams()
  for (const key of keys) {
    const value = filters[key]
    if (value) params.set(key, value)
  }
  if (filters.page && filters.page > 1) params.set('page', String(filters.page))
  const query = params.toString()
  return query ? `${base}?${query}` : base
}

function readFilters<Key extends string>(
  params: URLSearchParams,
  keys: readonly Key[],
): ListFilters<Key> {
  const values: Partial<Record<string, string>> = {}
  for (const key of keys) {
    const value = params.get(key)
    if (value) values[key] = value
  }
  const page = Number(params.get('page'))
  return {
    ...(values as Partial<Record<Key, string>>),
    ...(Number.isInteger(page) && page > 1 && { page }),
  }
}

/** A list's filters and page, kept in the address: a reload or shared link keeps them.
 * A changed filter starts at page 1. */
export function useListFilters<Key extends string>(keys: readonly Key[]) {
  const [params, setParams] = useSearchParams()
  const filters = readFilters(params, keys)

  const update = (key: Key, value: string) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    next.delete('page')
    setParams(next, { replace: true })
  }
  const clear = () => {
    const next = new URLSearchParams(params)
    for (const key of [...keys, 'page']) next.delete(key)
    setParams(next, { replace: true })
  }
  const goToPage = useCallback(
    (page: number) =>
      setParams(
        (previous) => {
          const next = new URLSearchParams(previous)
          if (page > 1) next.set('page', String(page))
          else next.delete('page')
          return next
        },
        { replace: true },
      ),
    [setParams],
  )
  return { filters, filtered: keys.some((key) => filters[key]), update, clear, goToPage }
}

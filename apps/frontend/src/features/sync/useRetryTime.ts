import { useEffect, useReducer } from 'react'

import type { SyncJob } from '@/api/types'

/** Renders again when the job's `retry_at` passes: a poll with an unchanged answer renders
 * nothing, so the text would keep naming a time in the past. */
export function useRetryTime(job: SyncJob | null | undefined): void {
  const [, render] = useReducer((count: number) => count + 1, 0)
  const retryAt = job?.retry_at
  useEffect(() => {
    const wait = retryAt ? Date.parse(retryAt) - Date.now() : 0
    if (!(wait > 0)) return
    const timer = setTimeout(render, wait)
    return () => clearTimeout(timer)
  }, [retryAt])
}

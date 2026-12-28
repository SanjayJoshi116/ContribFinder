import { useEffect } from 'react'

import { isActive, isWorking } from '@/app/jobTransitions'

import { usePipelineJobs } from './pipeline'

/** The title in `index.html`. */
const APP_TITLE = 'ContribFinder'

// An active job was seen since this tab was last visible and idle: only then is "ready" news.
// Outside the component, so it survives the move from onboarding to the dashboard.
let followed = false

export function forgetFollowedRefresh(): void {
  followed = false
}

/** While the tab is hidden, its title follows the refresh pipeline: working, then ready. */
export function useTabTitle(): void {
  const jobs = usePipelineJobs(false)
  const [sync, analysis, discovery, generation] = jobs
  const current = jobs.find((job) => isActive(job))
  const active = !!current
  const working = isWorking(current)
  // Newer than every job before it: between two stages the last refresh's results are not ready.
  const ready =
    !active &&
    generation?.status === 'COMPLETED' &&
    [sync, analysis, discovery].every(
      (job) => !job || Date.parse(job.created_at) < Date.parse(generation.created_at),
    )

  useEffect(() => {
    if (active) followed = true
    const show = () => {
      if (!document.hidden) {
        if (!active) followed = false
        document.title = APP_TITLE
      } else if (working) {
        document.title = `Working… – ${APP_TITLE}`
      } else {
        document.title = ready && followed ? `Ready – ${APP_TITLE}` : APP_TITLE
      }
    }
    show()
    document.addEventListener('visibilitychange', show)
    return () => {
      document.removeEventListener('visibilitychange', show)
      document.title = APP_TITLE
    }
  }, [active, working, ready])
}

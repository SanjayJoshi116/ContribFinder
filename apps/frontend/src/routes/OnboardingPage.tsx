import { Navigate } from 'react-router'

import { Loading } from '@/components/Loading'
import { Button } from '@/components/ui/button'
import { SignInAgain } from '@/features/auth/SignInAgain'
import { isActive, isStalled } from '@/app/jobTransitions'
import { useStartSync, useSyncStatus } from '@/features/sync/api'
import {
  STALLED_NOTICE,
  failureMessage,
  needsSignIn,
  startErrorText,
  waitingText,
} from '@/features/sync/messages'
import { SyncSteps } from '@/features/sync/SyncSteps'
import { useTabTitle } from '@/features/sync/tabTitle'
import { useRetryTime } from '@/features/sync/useRetryTime'

export function OnboardingPage() {
  const status = useSyncStatus()
  const start = useStartSync()
  const job = status.data?.job ?? null
  useRetryTime(job)
  useTabTitle()

  if (status.isPending) return <Loading />
  // Only without data: a failed poll keeps the progress shown (ROUTE-2).
  if (!status.data) {
    return <p role="alert">Could not load sync status. Please refresh the page.</p>
  }
  // Already synced and nothing running: nothing to onboard. A completed sync carries
  // `last_synced_at` in the same answer, so this is the one redirect to the dashboard (ROUTE-9).
  if (status.data.last_synced_at && !isActive(job)) return <Navigate to="/app" replace />

  const failed = job && (job.status === 'FAILED' || job.status === 'CANCELLED')
  const failure = failed ? failureMessage(job) : null
  const stalled = isStalled(job)
  const waiting = job && !stalled ? waitingText(job) : null
  // From the failed job or from a rejected start (409 github_not_connected, ...): a start
  // rejected after a failure for another reason still needs sign-in.
  const signIn = (failure?.needsSignIn ?? false) || (start.isError && needsSignIn(start.error.code))

  return (
    <section className="space-y-6">
      <div className="space-y-2">
        <h1 className="text-2xl font-semibold">Analyzing your GitHub profile…</h1>
        <p className="text-muted-foreground">
          We&apos;re reading your public profile, profile README and repositories. This runs in the
          background — you can leave this page and come back.
        </p>
      </div>

      {job ? (
        <div className="rounded-lg border p-4">
          <SyncSteps job={job} />
          {stalled && (
            <p role="status" className="text-muted-foreground mt-4 text-sm">
              {STALLED_NOTICE}, or try again.
            </p>
          )}
          {waiting && (
            <p role="status" className="text-muted-foreground mt-4 text-sm">
              {waiting}
            </p>
          )}
        </div>
      ) : (
        <p className="text-muted-foreground">No sync has started yet.</p>
      )}

      {failure && (
        <p role="alert" className="border-destructive/40 text-destructive rounded-md border p-3">
          {failure.text}
        </p>
      )}

      {signIn ? (
        <SignInAgain />
      ) : (
        (!job || failed || stalled) && (
          <Button disabled={start.isPending} onClick={() => start.mutate()}>
            {job ? 'Try again' : 'Start sync'}
          </Button>
        )
      )}
      {start.isError && (
        <p role="alert" className="text-destructive text-sm">
          {startErrorText(start.error, start.submittedAt)}
        </p>
      )}
    </section>
  )
}

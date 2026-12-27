import { Button } from '@/components/ui/button'

import { useAccountActionPending, useLogoutOthers } from './api'

export function DevicesSection() {
  const logoutOthers = useLogoutOthers()
  const busy = useAccountActionPending()

  return (
    <section className="space-y-3 rounded-lg border p-4" aria-labelledby="devices-heading">
      <h2 id="devices-heading" className="font-medium">
        Signed-in devices
      </h2>
      <p className="text-muted-foreground text-sm">
        Signed in somewhere else? This ends your sessions on every other device. Nothing is deleted.
      </p>
      <Button variant="outline" size="sm" disabled={busy} onClick={() => logoutOthers.mutate()}>
        Sign out other devices
      </Button>
      {logoutOthers.isSuccess && (
        <p role="status" className="text-sm">
          Your other devices are signed out.
        </p>
      )}
      {logoutOthers.isError && (
        <p role="alert" className="text-destructive text-sm">
          Your other devices could not be signed out. Please try again.
        </p>
      )}
    </section>
  )
}

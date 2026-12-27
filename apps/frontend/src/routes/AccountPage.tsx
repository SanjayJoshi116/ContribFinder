import { Link } from 'react-router'

import { DataSection } from '@/features/auth/DataSection'
import { DevicesSection } from '@/features/auth/DevicesSection'
import { DisconnectSection } from '@/features/auth/DisconnectSection'

/** Needs no completed sync: whoever is signed in can disconnect and delete their data. */
export function AccountPage() {
  return (
    <>
      <Link to="/app" className="text-muted-foreground text-sm hover:underline">
        ← Back to recommendations
      </Link>
      <h1 className="text-2xl font-semibold">Account</h1>
      <DisconnectSection />
      <DevicesSection />
      <DataSection />
    </>
  )
}

import { LogIn } from 'lucide-react'

import { Button } from '@/components/ui/button'

import { signInUrl } from './returnPath'

/** The way in for signed-out visitors; `next` is the page to open afterwards. */
export function SignInButton({ next }: { next: string | null }) {
  return (
    <Button asChild size="lg">
      {/* Full-page navigation: the OAuth flow is a server redirect, not an XHR. */}
      <a href={signInUrl(next)}>
        <LogIn aria-hidden="true" />
        Continue with GitHub
      </a>
    </Button>
  )
}

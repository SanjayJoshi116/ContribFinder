import { useLocation } from 'react-router'

import { Button } from '@/components/ui/button'

import { signInUrl } from './returnPath'

/** Sign-in for a failure that it fixes, next to the failure's message; it returns to this page. */
export function SignInAgain() {
  const { pathname, search } = useLocation()
  return (
    <Button asChild size="sm">
      <a href={signInUrl(pathname + search)}>Sign in with GitHub again</a>
    </Button>
  )
}

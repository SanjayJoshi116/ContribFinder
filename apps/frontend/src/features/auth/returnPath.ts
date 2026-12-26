const GITHUB_SIGN_IN_URL = '/api/v1/auth/github'

/** A signed-in page of the app, and `.`/`..` segments, which a browser resolves (/app/../api is
 * no page of the app). The same rule as `_app_path` in the backend (accounts/views.py). */
const APP_PATH = /^\/app(?:[/?][^\p{Cc}\\]*)?$/u
const DOT_SEGMENT = /\/(?:\.|%2e){1,2}(?:\/|$)/i
const MAX_LENGTH = 500
const HOME = '/app'

/** `path` when signing in should return to it, else null. The dashboard is where sign-in leads
 * anyway, so it needs no path. */
export function keptPath(path: string | null): string | null {
  if (!path || path === HOME || path.length > MAX_LENGTH || !APP_PATH.test(path)) return null
  return DOT_SEGMENT.test(path.split(/[?#]/)[0]!) ? null : path
}

/** `address` with the page to return to, if there is one. */
function withReturn(address: string, path: string | null): string {
  const kept = keptPath(path)
  if (!kept) return address
  return `${address}${address.includes('?') ? '&' : '?'}next=${encodeURIComponent(kept)}`
}

/** Where sign-in with GitHub starts (a full-page navigation). */
export const signInUrl = (path: string | null) => withReturn(GITHUB_SIGN_IN_URL, path)

/** The sign-in page, for a visitor who is not signed in. */
export const signInPage = (path: string) => withReturn('/', path)

/** The sign-in page with the notice, for a signed-in request that answered 401. */
export const sessionEndedPage = (path: string) => withReturn('/?auth_error=session_ended', path)

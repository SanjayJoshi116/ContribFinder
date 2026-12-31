import type { Page } from '@playwright/test'

/** Where the stand-in for GitHub listens (scripts/e2e-github.mjs; the same address is in
 * config/settings/e2e.py). */
export const STAND_IN_PORT = 8002
export const STAND_IN_REQUESTS = `http://127.0.0.1:${STAND_IN_PORT}/_requests`

/** What it was asked: revocations, and addresses it does not know. */
export async function standInRequests(page: Page) {
  const answer = await page.request.get(STAND_IN_REQUESTS)
  return (await answer.json()) as { revoked: string[]; unknown: string[] }
}

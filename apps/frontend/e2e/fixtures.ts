import { readFileSync } from 'node:fs'

import { test as base, expect, type TestInfo } from '@playwright/test'

import { SESSIONS_FILE } from './sessions.ts'

/** Users created by `e2e_seed` (apps/backend/e2e). Tests that change data each own one of
 * `MUTATING_USERS`; the others only read (opening a detail page records a view, E2EC-4).
 * `e2e-devices-other` is a second session of `e2e-devices`. */
export type SeededUser =
  | 'e2e-dashboard'
  | 'e2e-unsynced'
  | 'e2e-save'
  | 'e2e-dismiss'
  | 'e2e-delete'
  | 'e2e-choose'
  | 'e2e-search'
  | 'e2e-logout'
  | 'e2e-devices'
  | 'e2e-devices-other'
  | 'e2e-disconnect'
  | 'e2e-delete-account'
  | 'e2e-awkward'
  | 'e2e-sync-failed'
  | 'e2e-waiting'
  | 'e2e-nothing-found'

// Written by the seed after this module loads (the backend web server), so read on first use.
let sessions: Record<string, string | string[]> | undefined

/** The session for this attempt. A user that tests change maps to one session per attempt (a
 * retry signs in as a copy the first attempt never touched); the rest map to one shared id.
 * `--repeat-each` and CLI `--retries` past the seeded copies fail here with the reason (E2EC-1).
 * A second run inside one `--ui` session cannot be told apart (same attempt numbers, servers
 * not re-seeded): it reuses changed data and fails on the test's own assertions (CR3-2). */
function sessionId(user: SeededUser, { retry, repeatEachIndex }: TestInfo): string {
  sessions ??= JSON.parse(readFileSync(SESSIONS_FILE, 'utf-8')) as Record<string, string | string[]>
  const ids = sessions[user]
  if (!ids) throw new Error(`No seeded session for ${user}; did the backend seed run?`)
  if (typeof ids === 'string') return ids
  if (repeatEachIndex > 0) {
    throw new Error(
      `--repeat-each is not supported for ${user}: it changes data, and each attempt needs a ` +
        'fresh seeded copy. Run npm run e2e again instead.',
    )
  }
  const id = ids[retry]
  if (!id) {
    throw new Error(
      `No seeded session for ${user}, attempt ${retry + 1}: the seed built ${ids.length}. ` +
        'Set RETRIES in playwright.config.ts (CLI --retries is not supported).',
    )
  }
  return id
}

/** Problems the pages reported so far; `take()` returns and clears them, for a test that causes
 * one on purpose. A later entry with the same text as a taken one (Chromium may log a blocked
 * load twice) is ignored, so it cannot fail the teardown (CR3-1). */
export type PageProblems = { readonly seen: readonly string[]; take(): string[] }

export const test = base.extend<{
  signInAs: (user: SeededUser) => Promise<void>
  pageProblems: PageProblems
}>({
  // Fails the test on any problem in its context: an uncaught error, a console error (Chromium
  // logs policy violations as one), an error answer or a failed load. `policy.spec.ts` proves
  // that they are noticed.
  pageProblems: [
    async ({ context, baseURL }, use) => {
      let seen: string[] = []
      const taken = new Set<string>()
      const report = (text: string) => {
        if (!taken.has(text)) seen.push(text)
      }
      context.on('weberror', (error) => report(`Uncaught ${String(error.error())}`))
      context.on('console', (message) => {
        const text = message.text()
        // The same failed load is reported below, with its address.
        if (message.type() !== 'error' || text.startsWith('Failed to load resource')) return
        report(text)
      })
      context.on('response', (response) => {
        // 401 is the normal answer to "who is signed in?" on every signed-out page.
        if (response.status() < 400 || response.status() === 401) return
        report(`${response.status()} ${response.request().method()} ${response.url()}`)
      })
      context.on('requestfailed', (request) => {
        const reason = request.failure()?.errorText ?? 'failed'
        // Leaving a page cancels its requests. A blocked foreign address is a policy violation.
        if (reason === 'net::ERR_ABORTED' || !request.url().startsWith(`${baseURL}/`)) return
        report(`${reason} ${request.method()} ${request.url()}`)
      })
      await use({
        get seen() {
          return seen
        },
        take() {
          const result = seen
          seen = []
          for (const text of result) taken.add(text)
          return result
        },
      })
      expect(seen, 'Problems reported by the page').toEqual([])
    },
    { auto: true },
  ],
  signInAs: async ({ context, baseURL }, use, testInfo) => {
    await use(async (user) => {
      await context.addCookies([
        {
          name: 'sessionid',
          value: sessionId(user, testInfo),
          url: baseURL!,
          httpOnly: true,
          sameSite: 'Lax',
        },
      ])
    })
  },
})

export { expect }

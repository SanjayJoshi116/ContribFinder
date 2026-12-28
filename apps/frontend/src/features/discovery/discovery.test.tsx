import { screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { DiscoveryStatus, SyncJob } from '@/api/types'
import {
  EMPTY_POOL,
  ME,
  NEVER_DISCOVERED,
  SYNCED_USER,
  discoveryJob,
  json,
  minutesAhead,
  mockFetch,
  renderRoute,
} from '@/test/render'

import { formatRelative } from '@/lib/format'

import { describeDiscovery, discoveryFailure, discoveryProgress } from './messages'

const NOW = new Date('2026-09-28T12:00:00Z').getTime()
const POOL = { ...EMPTY_POOL, total: 120, eligible: 95, awaiting_analysis: 15, ineligible: 10 }

function status(job: SyncJob | null, completed: string | null = null): DiscoveryStatus {
  return { job, last_completed_at: completed, pool: POOL } as DiscoveryStatus
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('describeDiscovery', () => {
  it('reports an active run', () => {
    const message = describeDiscovery(status(discoveryJob('RUNNING') as SyncJob), NOW)
    expect(message).toEqual({ text: 'Finding projects that match your profile…', alert: false })
  })

  it('reports the eligible count and when discovery last completed', () => {
    const message = describeDiscovery(
      status(discoveryJob('COMPLETED') as SyncJob, '2026-09-28T10:00:00Z'),
      NOW,
    )
    expect(message.text).toBe('95 candidate projects found · updated 2 hours ago')
    expect(message.text).not.toMatch(/%/)
  })

  it('has a state before the first run', () => {
    expect(describeDiscovery(NEVER_DISCOVERED as DiscoveryStatus).text).toMatch(
      /after your profile is ready/,
    )
  })

  it('maps failure codes to readable messages', () => {
    expect(discoveryFailure(discoveryJob('FAILED', 'github_auth_invalid') as SyncJob)).toMatch(
      /sign in with github again/i,
    )
    expect(discoveryFailure(discoveryJob('FAILED', 'github_rate_limited') as SyncJob)).toMatch(
      /limiting requests/,
    )
    expect(discoveryFailure(discoveryJob('FAILED', 'weird') as SyncJob)).toMatch(
      /stopped unexpectedly/,
    )
  })

  it('formats relative times, never in the future', () => {
    expect(formatRelative('2026-09-28T11:59:40Z', NOW)).toBe('this minute')
    expect(formatRelative('2026-09-26T12:00:00Z', NOW)).toBe('2 days ago')
    // 90 s ahead (clock skew) reads as now.
    expect(formatRelative('2026-09-28T12:01:30Z', NOW)).toBe('this minute')
    // The unit is chosen after rounding: never "60 minutes" or "24 hours".
    expect(formatRelative('2026-09-28T11:00:01Z', NOW)).toBe('1 hour ago')
    expect(formatRelative('2026-09-27T12:00:01Z', NOW)).toBe('yesterday')
    expect(formatRelative('2026-09-28T11:15:00Z', NOW)).toBe('45 minutes ago')
  })

  it('says when signing in is the fix', () => {
    const signIn = (code: string) =>
      describeDiscovery(status(discoveryJob('FAILED', code) as SyncJob), NOW).signIn
    expect(signIn('github_auth_invalid')).toBe(true)
    expect(signIn('github_rate_limited')).toBe(false)
  })

  it('gives a stalled run the stalled notice, not finding projects', () => {
    const job = { ...discoveryJob('RUNNING'), stalled: true } as SyncJob
    const { text } = describeDiscovery(status(job), NOW)
    expect(text).toMatch(/^Background work stopped/)
    expect(text).not.toMatch(/finding projects/i)
  })

  it('says why a run waits and until when, not that it finds projects', () => {
    const { retry_at } = minutesAhead(5)
    const job = { ...discoveryJob('RETRYING', 'github_unavailable'), retry_at } as SyncJob
    const { text, alert } = describeDiscovery(status(job))
    expect(text).toMatch(/^GitHub is not responding right now\. Trying again at .+\.$/)
    expect(alert).toBe(false)
    const waiting = { ...discoveryJob('PENDING'), waiting: true } as SyncJob
    expect(describeDiscovery(status(waiting)).text).toMatch(/^Waiting to start/)
  })

  it('names the time a failed run is worth repeating', () => {
    const { retry_at } = minutesAhead(40)
    const job = { ...discoveryJob('FAILED', 'github_rate_limited'), retry_at } as SyncJob
    expect(discoveryFailure(job)).toMatch(/Refresh after .+ to look for projects again\.$/)
  })

  it('uses the shared GitHub reason, with its own next step', () => {
    expect(discoveryFailure(discoveryJob('FAILED', 'github_not_connected') as SyncJob)).toBe(
      'Your GitHub account is not connected. Sign in with GitHub to find projects.',
    )
  })
})

describe('discoveryProgress', () => {
  const at = (step: string, extra: object = {}) =>
    ({
      ...discoveryJob('RUNNING'),
      steps: { [step]: 'running' },
      progress: { done: 25, total: 60 },
      ...extra,
    }) as unknown as SyncJob

  it('says what is counted', () => {
    expect(discoveryProgress(at('search'))).toBe('25 of 60 searches done')
    expect(discoveryProgress(at('analysis'))).toBe('25 of 60 projects checked')
  })

  it('counts nothing without a progress, nor for a stalled run', () => {
    expect(discoveryProgress(at('analysis', { progress: null }))).toBeNull()
    expect(discoveryProgress(at('analysis', { stalled: true }))).toBeNull()
    expect(discoveryProgress(null)).toBeNull()
  })
})

describe('discovery card', () => {
  const ME_ROUTE = { 'GET /api/v1/auth/me': () => json(ME) }

  it('shows the count outside the live region', async () => {
    const job = {
      ...discoveryJob('RUNNING'),
      steps: { analysis: 'running' },
      progress: { done: 25, total: 60 },
    }
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/discovery/status': () => json(status(job as unknown as SyncJob)),
    })
    renderRoute('/app')
    const count = await screen.findByText('25 of 60 projects checked')
    expect(count.closest('[aria-live], [role="status"]')).toBeNull()
    expect(screen.getByText(/^Finding projects that match/)).toBeInTheDocument()
  })

  it('moves from finding to completed without a reload', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    let calls = 0
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/discovery/status': () => {
        calls += 1
        return calls === 1
          ? json(status(discoveryJob('RUNNING') as SyncJob))
          : json(status(discoveryJob('COMPLETED') as SyncJob, new Date().toISOString()))
      },
    })
    renderRoute('/app')

    const card = await screen.findByRole('region', { name: 'Project discovery' })
    expect(await within(card).findByText(/finding projects/i)).toBeInTheDocument()

    await vi.advanceTimersByTimeAsync(3100)
    expect(await within(card).findByText(/95 candidate projects found/)).toBeInTheDocument()
    expect(card.textContent).not.toMatch(/\d+\s*%/)
  })

  it('advances "updated …" while the card is shown', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/discovery/status': () =>
        json(status(discoveryJob('COMPLETED') as SyncJob, new Date().toISOString())),
    })
    renderRoute('/app')
    const card = await screen.findByRole('region', { name: 'Project discovery' })
    expect(await within(card).findByText(/updated this minute/)).toBeInTheDocument()

    await vi.advanceTimersByTimeAsync(60 * 60 * 1000)

    expect(await within(card).findByText(/updated 1 hour ago/)).toBeInTheDocument()
  })

  it('follows a running discovery while the profile is not analyzed yet', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    let calls = 0
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/profile': () =>
        json({ error: { code: 'not_analyzed', message: 'Not built yet.' } }, 404),
      'GET /api/v1/discovery/status': () => {
        calls += 1
        return json(status(discoveryJob(calls === 1 ? 'RUNNING' : 'COMPLETED') as SyncJob))
      },
    })
    renderRoute('/app')

    expect(await screen.findByText('Finding projects…')).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Project discovery' })).not.toBeInTheDocument()
    await vi.advanceTimersByTimeAsync(3100)
    await waitFor(() => expect(screen.queryByText('Finding projects…')).not.toBeInTheDocument())
    expect(calls).toBeGreaterThanOrEqual(2)
  })

  it('gives the same reason in the header and on the card while a run waits', async () => {
    const { retry_at } = minutesAhead(5)
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/discovery/status': () =>
        json(status({ ...discoveryJob('RETRYING', 'github_unavailable'), retry_at } as SyncJob)),
    })
    renderRoute('/app')
    await screen.findByRole('region', { name: 'Project discovery' })
    expect(await screen.findAllByText(/not responding right now\. Trying again at/)).toHaveLength(2)
    expect(screen.queryByText(/finding projects/i)).not.toBeInTheDocument()
  })

  it('shows a failure as an alert', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/discovery/status': () =>
        json(status(discoveryJob('FAILED', 'github_unavailable') as SyncJob)),
    })
    renderRoute('/app')
    const card = await screen.findByRole('region', { name: 'Project discovery' })
    expect(within(card).getByRole('alert')).toHaveTextContent(/not responding/)
  })
})

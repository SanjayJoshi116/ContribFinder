import { screen, waitFor } from '@testing-library/react'
import { act } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  COMPLETED_JOB,
  ME,
  NEVER_DISCOVERED,
  NEVER_GENERATED,
  SYNCED_USER,
  callsTo,
  discoveryJob,
  json,
  mockFetch,
  renderRoute,
} from '@/test/render'

const USUAL = 'ContribFinder'
const WORKING = 'Working… – ContribFinder'
const READY = 'Ready – ContribFinder'
const HIDDEN_POLL = 15_100

const generation = (status: string, created_at: string) => ({
  ...COMPLETED_JOB,
  id: 9,
  job_type: 'recommendation_generation',
  status,
  steps: { recommendations: status === 'COMPLETED' ? 'done' : 'running' },
  created_at,
})

/** The pipeline's jobs, changed by a test as the backend would. */
let jobs: { sync: object; discovery: object | null; generation: object | null; synced: boolean }

const routes = () => ({
  'GET /api/v1/auth/me': () => json(ME),
  ...SYNCED_USER,
  'GET /api/v1/sync/status': () =>
    json({ job: jobs.sync, last_synced_at: jobs.synced ? COMPLETED_JOB.completed_at : null }),
  'GET /api/v1/discovery/status': () => json({ ...NEVER_DISCOVERED, job: jobs.discovery }),
  'GET /api/v1/recommendations/status': () => json({ ...NEVER_GENERATED, job: jobs.generation }),
})

const RUNNING_SYNC = { ...COMPLETED_JOB, status: 'RUNNING', steps: { profile: 'running' } }
const OLD_GENERATION = generation('COMPLETED', '2026-09-27T10:00:00Z')
const NEW_GENERATION = generation('COMPLETED', '2026-09-28T10:02:00Z')

function hideTab(hidden: boolean) {
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(hidden)
  vi.spyOn(document, 'visibilityState', 'get').mockReturnValue(hidden ? 'hidden' : 'visible')
  act(() => {
    document.dispatchEvent(new Event('visibilitychange'))
    window.dispatchEvent(new Event('visibilitychange')) // what React Query listens to
  })
}

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  document.title = USUAL
  jobs = { sync: RUNNING_SYNC, discovery: null, generation: OLD_GENERATION, synced: true }
})

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

async function finishInBackground() {
  jobs = { ...jobs, sync: COMPLETED_JOB, synced: true, discovery: discoveryJob('RUNNING') }
  await pass(HIDDEN_POLL)
  await waitFor(() => expect(document.title).toBe(WORKING))
  jobs = { ...jobs, discovery: discoveryJob('COMPLETED'), generation: NEW_GENERATION }
  await pass(HIDDEN_POLL)
}

describe('tab title', () => {
  it('follows a refresh in a hidden tab, and is the usual one again in the tab', async () => {
    mockFetch(routes())
    renderRoute('/app')
    expect(await screen.findByText('Syncing GitHub data…')).toBeInTheDocument()
    expect(document.title).toBe(USUAL)

    hideTab(true)
    expect(document.title).toBe(WORKING)
    await finishInBackground()
    await waitFor(() => expect(document.title).toBe(READY))

    hideTab(false)
    expect(document.title).toBe(USUAL)
    hideTab(true) // seen: no longer news
    expect(document.title).toBe(USUAL)
  })

  it('says ready after a first run that moved on from onboarding', async () => {
    jobs = { ...jobs, generation: null, synced: false }
    mockFetch(routes())
    const { router } = renderRoute('/onboarding')
    await screen.findByRole('list', { name: 'Sync progress' })
    hideTab(true)
    await finishInBackground()
    await waitFor(() => expect(document.title).toBe(READY))
    expect(router.state.location.pathname).toBe('/app')
  })

  it('does not say ready when the discovery fails', async () => {
    mockFetch(routes())
    renderRoute('/app')
    await screen.findByText('Syncing GitHub data…')
    hideTab(true)
    jobs = { ...jobs, sync: COMPLETED_JOB, discovery: discoveryJob('FAILED', 'github_error') }
    await pass(HIDDEN_POLL)
    await waitFor(() => expect(document.title).toBe(USUAL))
  })

  it('asks for nothing in a hidden tab without an active job', async () => {
    jobs = { ...jobs, sync: COMPLETED_JOB }
    const fetchMock = mockFetch(routes())
    renderRoute('/app')
    await screen.findByText(/last synced/i)
    await pass(1000)
    hideTab(true)
    const before = fetchMock.mock.calls.length
    await pass(10 * HIDDEN_POLL)
    expect(fetchMock.mock.calls.length).toBe(before)
    expect(document.title).toBe(USUAL)
  })

  it('polls more slowly while hidden', async () => {
    const fetchMock = mockFetch(routes())
    renderRoute('/app')
    await screen.findByText('Syncing GitHub data…')
    hideTab(true)
    await pass(2100) // the poll already planned while visible
    const before = callsTo(fetchMock, 'GET', '/api/v1/sync/status').length
    await pass(60_000)
    const polls = callsTo(fetchMock, 'GET', '/api/v1/sync/status').length - before
    expect(polls).toBeGreaterThanOrEqual(3)
    expect(polls).toBeLessThanOrEqual(4)
  })
})

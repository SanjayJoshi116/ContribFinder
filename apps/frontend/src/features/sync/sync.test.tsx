import type { QueryClient } from '@tanstack/react-query'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/api/client'
import { startErrorText } from '@/features/sync/messages'
import {
  COMPLETED_JOB,
  COVERAGE,
  ME,
  REPO,
  SKILLS,
  SYNCED_USER,
  callsTo,
  changingVersions,
  json,
  minutesAhead,
  mockFetch,
  page,
  renderRoute,
} from '@/test/render'

const ME_ROUTE = { 'GET /api/v1/auth/me': () => json(ME) }
const NEVER_SYNCED = { 'GET /api/v1/sync/status': () => json({ job: null, last_synced_at: null }) }

const cooldown = new ApiError(429, 'sync_cooldown', 'A sync ran recently.', undefined, 240)

function job(overrides: Record<string, unknown>) {
  return { ...COMPLETED_JOB, completed_at: null, ...overrides }
}

beforeEach(() => {
  document.cookie = 'csrftoken=test-csrf-token'
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('app redirect', () => {
  it('sends never-synced users to onboarding', async () => {
    mockFetch({ ...ME_ROUTE, ...NEVER_SYNCED })
    const { router } = renderRoute('/app')

    await waitFor(() => expect(router.state.location.pathname).toBe('/onboarding'))
    expect(await screen.findByRole('button', { name: /start sync/i })).toBeInTheDocument()
  })
})

describe('onboarding', () => {
  it(
    'shows step progress and moves to the app when the sync completes',
    { timeout: 10_000 },
    async () => {
      let polls = 0
      mockFetch({
        ...ME_ROUTE,
        ...SYNCED_USER,
        'GET /api/v1/sync/status': () => {
          polls += 1
          return polls === 1
            ? json({
                job: job({
                  status: 'RUNNING',
                  steps: { profile: 'done', readme: 'not_found', repositories: 'running' },
                }),
                last_synced_at: null,
              })
            : json({ job: COMPLETED_JOB, last_synced_at: COMPLETED_JOB.completed_at })
        },
      })
      const { router } = renderRoute('/onboarding')

      const steps = await screen.findByRole('list', { name: /sync progress/i })
      const items = within(steps).getAllByRole('listitem')
      expect(items.map((li) => li.getAttribute('data-state'))).toEqual([
        'done',
        'not_found',
        'running',
        'pending',
        'pending',
        'pending',
        'pending',
        'pending',
      ])
      expect(within(items[7]).getByText('Building profile')).toBeInTheDocument()
      expect(within(items[1]).getByText('Not found')).toBeInTheDocument()

      // The next poll (every 2 s) reports COMPLETED.
      await waitFor(() => expect(router.state.location.pathname).toBe('/app'), { timeout: 5000 })
      expect(
        await screen.findByRole('heading', { name: /welcome, the octocat/i }),
      ).toBeInTheDocument()
    },
  )

  it('asks to sign in again when GitHub access is invalid', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: job({ status: 'FAILED', error_code: 'github_auth_invalid' }),
          last_synced_at: null,
        }),
    })
    renderRoute('/onboarding')

    expect(await screen.findByRole('alert')).toHaveTextContent(/expired or was revoked/i)
    expect(screen.getByRole('link', { name: /sign in with github again/i })).toHaveAttribute(
      'href',
      '/api/v1/auth/github',
    )
    expect(screen.queryByRole('button', { name: /try again/i })).not.toBeInTheDocument()
  })

  it('offers a retry for other failures and starts a new sync', async () => {
    let started = false
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: started
            ? job({ id: 2, status: 'PENDING', steps: {} })
            : job({ status: 'FAILED', error_code: 'github_unavailable' }),
          last_synced_at: null,
        }),
      'POST /api/v1/profile/sync': () => {
        started = true
        return json(job({ id: 2, status: 'PENDING', steps: {} }), 202)
      },
    })
    renderRoute('/onboarding')

    expect(await screen.findByRole('alert')).toHaveTextContent(/not responding/i)
    await userEvent.click(screen.getByRole('button', { name: /try again/i }))

    await waitFor(() =>
      expect(
        fetchMock.mock.calls.some(
          ([url, init]) => url === '/api/v1/profile/sync' && init?.method === 'POST',
        ),
      ).toBe(true),
    )
    await waitFor(() => expect(screen.queryByRole('alert')).not.toBeInTheDocument())
  })

  it('says a stalled sync stopped and offers to try again', async () => {
    let started = false
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: started
            ? job({ id: 2, status: 'PENDING', steps: {} })
            : job({ status: 'RUNNING', steps: { profile: 'running' }, stalled: true }),
          last_synced_at: null,
        }),
      'POST /api/v1/profile/sync': () => {
        started = true
        return json(job({ id: 2, status: 'PENDING', steps: {} }), 202)
      },
    })
    renderRoute('/onboarding')

    expect(await screen.findByText(/Background work stopped/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /try again/i }))
    await waitFor(() => expect(callsTo(fetchMock, 'POST', '/api/v1/profile/sync')).toHaveLength(1))
    await waitFor(() =>
      expect(screen.queryByText(/Background work stopped/)).not.toBeInTheDocument(),
    )
  })

  it('shows the running step of a stalled sync as stopped, without a spinner', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: job({ status: 'RUNNING', steps: { repositories: 'running' }, stalled: true }),
          last_synced_at: null,
        }),
    })
    renderRoute('/onboarding')

    const steps = await screen.findByRole('list', { name: 'Sync progress' })
    const step = within(steps).getByText('Repositories').closest('li')!
    expect(step).toHaveTextContent('Stopped')
    expect(step).not.toHaveTextContent('In progress')
    expect(step.querySelector('.animate-spin')).toBeNull()
  })

  it.each([false, true])('shows how far the running step is (stalled: %s)', async (stalled) => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: job({
            status: 'RUNNING',
            steps: { repositories: 'done', languages: 'running' },
            progress: { done: 12, total: 40 },
            stalled,
          }),
          last_synced_at: null,
        }),
    })
    renderRoute('/onboarding')

    const steps = await screen.findByRole('list', { name: 'Sync progress' })
    const counted = within(steps)
      .getAllByRole('listitem')
      .filter((item) => item.textContent?.includes('12 of 40'))
    if (stalled) {
      expect(counted).toEqual([])
    } else {
      expect(counted).toHaveLength(1)
      expect(counted[0]).toHaveTextContent('LanguagesIn progress · 12 of 40')
    }
  })

  it('shows an unknown step state as waiting', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: job({ status: 'RUNNING', steps: { profile: 'done', readme: 'brand_new_state' } }),
          last_synced_at: null,
        }),
    })
    renderRoute('/onboarding')

    const steps = await screen.findByRole('list', { name: 'Sync progress' })
    expect(within(steps).getByText('Profile README').closest('li')).toHaveTextContent('Waiting')
    expect(within(steps).getByText('Profile').closest('li')).toHaveTextContent('Done')
  })

  it('offers sign-in when Start sync finds GitHub not connected', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...NEVER_SYNCED,
      'POST /api/v1/profile/sync': () =>
        json(
          {
            error: {
              code: 'github_not_connected',
              message: 'Your GitHub account is not connected.',
            },
          },
          409,
        ),
    })
    renderRoute('/onboarding')

    await userEvent.click(await screen.findByRole('button', { name: 'Start sync' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(/not connected/i)
    expect(screen.getByRole('link', { name: 'Sign in with GitHub again' })).toBeInTheDocument()
  })

  it('offers sign-in when Try again finds GitHub not connected after another failure', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: job({ status: 'FAILED', error_code: 'github_rate_limited' }),
          last_synced_at: null,
        }),
      'POST /api/v1/profile/sync': () =>
        json(
          {
            error: {
              code: 'github_not_connected',
              message: 'Your GitHub account is not connected.',
            },
          },
          409,
        ),
    })
    renderRoute('/onboarding')

    await userEvent.click(await screen.findByRole('button', { name: 'Try again' }))

    expect(
      await screen.findByRole('link', { name: 'Sign in with GitHub again' }),
    ).toBeInTheDocument()
  })

  it('shows the same cooldown message as the dashboard', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: job({ status: 'RUNNING', steps: { profile: 'running' }, stalled: true }),
          last_synced_at: null,
        }),
      'POST /api/v1/profile/sync': () =>
        new Response(
          JSON.stringify({ error: { code: 'sync_cooldown', message: 'A sync ran recently.' } }),
          { status: 429, headers: { 'Content-Type': 'application/json', 'Retry-After': '240' } },
        ),
    })
    renderRoute('/onboarding')

    await userEvent.click(await screen.findByRole('button', { name: /try again/i }))

    expect(await screen.findByText(/you can refresh again after /i)).toBeInTheDocument()
  })

  it('keeps the progress when a status poll fails', async () => {
    let fail = false
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        fail
          ? json({ error: { code: 'unavailable', message: 'Down.' } }, 503)
          : json({
              job: job({ status: 'RUNNING', steps: { profile: 'running' } }),
              last_synced_at: null,
            }),
    })
    const { queryClient } = renderRoute('/onboarding')
    expect(await screen.findByText(/analyzing your github profile/i)).toBeInTheDocument()

    fail = true
    await queryClient.refetchQueries({ queryKey: ['sync', 'status'] })

    await waitFor(() => expect(queryClient.getQueryState(['sync', 'status'])?.status).toBe('error'))
    expect(screen.getByText(/analyzing your github profile/i)).toBeInTheDocument()
    expect(screen.queryByText(/could not load sync status/i)).not.toBeInTheDocument()
  })

  it('says that a sync nobody picked up waits to start', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({ job: job({ status: 'PENDING', steps: {}, waiting: true }), last_synced_at: null }),
    })
    renderRoute('/onboarding')
    expect(await screen.findByText(/^Waiting to start/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /try again/i })).not.toBeInTheDocument()
  })

  it('explains automatic retries while RETRYING', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: job({ status: 'RETRYING', steps: { profile: 'failed' } }),
          last_synced_at: null,
        }),
    })
    renderRoute('/onboarding')
    expect(await screen.findByText(/trying again automatically/i)).toBeInTheDocument()
  })
})

describe('dashboard', () => {
  const syncIs = (fields: Record<string, unknown>) => ({
    ...ME_ROUTE,
    ...SYNCED_USER,
    'GET /api/v1/sync/status': () =>
      json({ job: job(fields), last_synced_at: COMPLETED_JOB.completed_at }),
  })

  it('says why a sync waits and until when, then drops the time once it has passed', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const { retry_at, time } = minutesAhead(5)
    mockFetch(syncIs({ status: 'RETRYING', error_code: 'github_rate_limited', retry_at }))
    renderRoute('/app')

    const status = await screen.findByText(/GitHub is limiting requests right now/)
    expect(status).toHaveTextContent(`Trying again at ${time}.`)
    expect(screen.queryByText('Syncing GitHub data…')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Refresh' })).toBeDisabled()

    await vi.advanceTimersByTimeAsync(5 * 60_000 + 1000)
    expect(await screen.findByText(/Trying again automatically\./)).toBeInTheDocument()
  })

  it('says that a sync nobody picked up waits to start, and continues once it runs', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    let picked = false
    mockFetch({
      ...syncIs({}),
      'GET /api/v1/sync/status': () =>
        json({
          job: job(
            picked
              ? { status: 'RUNNING', steps: { analysis: 'running' } }
              : { status: 'PENDING', waiting: true },
          ),
          last_synced_at: COMPLETED_JOB.completed_at,
        }),
    })
    renderRoute('/app')
    expect(await screen.findByText(/^Waiting to start/)).toBeInTheDocument()
    picked = true
    await vi.advanceTimersByTimeAsync(2100)
    expect(await screen.findByText('Analyzing your profile…')).toBeInTheDocument()
  })

  it('advises to try again after the end of a long rate limit', async () => {
    const { retry_at, time } = minutesAhead(40)
    mockFetch(syncIs({ status: 'FAILED', error_code: 'github_rate_limited', retry_at }))
    renderRoute('/app')
    expect(await screen.findByText(/Last refresh failed/)).toHaveTextContent(
      `Please try again after ${time}.`,
    )
  })

  it('shows profile, repositories and last-synced time', async () => {
    mockFetch({ ...ME_ROUTE, ...SYNCED_USER })
    renderRoute('/app')

    expect(
      await screen.findByRole('heading', { name: /welcome, the octocat/i }),
    ).toBeInTheDocument()
    expect(await screen.findByText('Builds tools')).toBeInTheDocument()
    expect(screen.getByText(/last synced/i)).toBeInTheDocument()
    const repos = screen.getByRole('list', { name: 'Repositories' })
    expect(within(repos).getByRole('link', { name: 'octocat/tools' })).toHaveAttribute(
      'href',
      'https://github.com/octocat/tools',
    )
    expect(within(repos).getByText('cli')).toBeInTheDocument()
  })

  it('says what the last sync could not read, and nothing without gaps', async () => {
    const coverage = {
      ...COVERAGE,
      repositories_total: 240,
      repositories_read: 100,
      unfinished_steps: ['contributions'],
    }
    const status = (value: unknown) => () =>
      json({ job: COMPLETED_JOB, last_synced_at: COMPLETED_JOB.completed_at, coverage: value })
    mockFetch({ ...ME_ROUTE, ...SYNCED_USER, 'GET /api/v1/sync/status': status(coverage) })
    const { unmount } = renderRoute('/app')
    expect(await screen.findByText(/read 100 of 240 repositories/i)).toHaveTextContent(
      /contributions\. refresh to add/i,
    )
    unmount()

    const complete = { ...coverage, repositories_read: 240, unfinished_steps: [] }
    mockFetch({ ...ME_ROUTE, ...SYNCED_USER, 'GET /api/v1/sync/status': status(complete) })
    renderRoute('/app')
    expect(await screen.findByText(/last synced/i)).toBeInTheDocument()
    expect(screen.queryByText(/of 240 repositories|refresh to add/i)).not.toBeInTheDocument()
  })

  it('lists repositories from every page', async () => {
    const repo = (name: string) => ({
      ...REPO,
      id: 100 + name.length,
      name,
      full_name: `octocat/${name}`,
      html_url: `https://github.com/octocat/${name}`,
    })
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/profile/repositories?page_size=100': () =>
        json({
          count: 2,
          next: 'http://testserver/api/v1/profile/repositories?page=2&page_size=100',
          previous: null,
          results: [repo('first')],
        }),
      'GET /api/v1/profile/repositories?page=2&page_size=100': () =>
        json({ count: 2, next: null, previous: null, results: [repo('second')] }),
    })
    renderRoute('/app')

    const repos = await screen.findByRole('list', { name: 'Repositories' })
    expect(await within(repos).findByRole('link', { name: 'octocat/second' })).toBeInTheDocument()
    expect(within(repos).getByRole('link', { name: 'octocat/first' })).toBeInTheDocument()
    expect(
      callsTo(fetchMock, 'GET', '/api/v1/profile/repositories?page=2&page_size=100'),
    ).toHaveLength(1)
  })

  it('refresh starts a sync', async () => {
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'POST /api/v1/profile/sync': () => json(job({ id: 3, status: 'PENDING', steps: {} }), 202),
    })
    renderRoute('/app')

    await userEvent.click(await screen.findByRole('button', { name: /refresh/i }))

    expect(await screen.findByRole('status')).toHaveTextContent('Syncing GitHub data…')
    expect(screen.getByRole('button', { name: /refresh/i })).toBeDisabled()
    const post = fetchMock.mock.calls.find(([, init]) => init?.method === 'POST')!
    expect(new Headers(post[1]!.headers).get('X-CSRFToken')).toBe('test-csrf-token')
  })

  it('keeps the started sync when an older status answer arrives after the start', async () => {
    const started = job({ id: 3, status: 'PENDING', steps: {} })
    const rendered: { client?: QueryClient } = {}
    let statusCalls = 0
    let releaseOld = () => {}
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/sync/status': (init) => {
        statusCalls += 1
        if (statusCalls === 1) return SYNCED_USER['GET /api/v1/sync/status']!(init)
        if (statusCalls === 2) {
          // A focus refetch from before the start: answers with the previous finished job.
          return new Promise<Response>((resolve) => {
            releaseOld = () => resolve(SYNCED_USER['GET /api/v1/sync/status']!(init) as Response)
          })
        }
        return json({ job: started, last_synced_at: COMPLETED_JOB.completed_at })
      },
      'POST /api/v1/profile/sync': () => {
        void rendered.client!.refetchQueries({ queryKey: ['sync', 'status'] })
        return json(started, 202)
      },
    })
    const { queryClient } = renderRoute('/app')
    rendered.client = queryClient

    await userEvent.click(await screen.findByRole('button', { name: /refresh/i }))
    expect(await screen.findByRole('status')).toHaveTextContent('Syncing GitHub data…')
    releaseOld()

    await waitFor(
      () => expect(callsTo(fetchMock, 'GET', '/api/v1/sync/status').length).toBeGreaterThan(2),
      { timeout: 4000 },
    )
    expect(screen.getByRole('status')).toHaveTextContent('Syncing GitHub data…')
  })

  it('explains the cooldown using Retry-After', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'POST /api/v1/profile/sync': () =>
        new Response(
          JSON.stringify({ error: { code: 'sync_cooldown', message: 'A sync ran recently.' } }),
          { status: 429, headers: { 'Content-Type': 'application/json', 'Retry-After': '240' } },
        ),
    })
    renderRoute('/app')

    const before = Date.now()
    await userEvent.click(await screen.findByRole('button', { name: /refresh/i }))

    const text = (await screen.findByRole('status')).textContent ?? ''
    // The clock time 240 s after the click (either minute, if the click crossed one).
    const times = [before, Date.now()].map((at) =>
      startErrorText(cooldown, at).replace(/.*after /, ''),
    )
    expect(text).toMatch(/you can refresh again after /i)
    expect(times.some((time) => text.endsWith(time))).toBe(true)
  })
})

describe('choosing repositories', () => {
  const EXCLUDED = 'PUT /api/v1/profile/repositories/excluded'
  const REPOS = [
    REPO,
    { ...REPO, id: 12, full_name: 'octocat/course', counts_for_profile: false },
    { ...REPO, id: 13, full_name: 'octocat/forked', is_fork: true },
  ]
  const LIST = { 'GET /api/v1/profile/repositories?page_size=100': () => page(REPOS) }

  const choose = async () =>
    userEvent.click(await screen.findByRole('button', { name: 'Choose repositories' }))
  const box = (name: string) =>
    screen.getByRole('checkbox', { name: `Count octocat/${name} for my profile` })
  const marks = () => screen.queryAllByText('left out of your profile')

  it('edits a draft that Cancel throws away', async () => {
    const fetchMock = mockFetch({ ...ME_ROUTE, ...SYNCED_USER, ...LIST })
    renderRoute('/app')
    await choose()

    expect(screen.getAllByRole('checkbox')).toHaveLength(2) // none for the fork
    expect(box('tools')).toHaveFocus()
    expect(box('tools')).toBeChecked()
    expect(box('course')).not.toBeChecked()
    const save = screen.getByRole('button', { name: 'Save' })
    expect(save).toBeDisabled()
    await userEvent.click(box('tools'))
    expect(save).toBeEnabled()
    await userEvent.click(box('tools'))
    expect(save).toBeDisabled()

    await userEvent.click(box('tools'))
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.getByRole('button', { name: 'Choose repositories' })).toHaveFocus()
    expect(marks()).toHaveLength(1)
    await choose()
    expect(box('tools')).toBeChecked()
    expect(fetchMock.mock.calls.some(([, init]) => init?.method === 'PUT')).toBe(false)
  })

  const analysis = (id: number, status: string) => ({
    ...COMPLETED_JOB,
    id,
    job_type: 'profile_analysis',
    status,
    steps: { analysis: status === 'FAILED' ? 'failed' : 'pending' },
    created_at: new Date().toISOString(),
  })
  const statusWith = (job: unknown) =>
    json({ job: COMPLETED_JOB, analysis: job, last_synced_at: COMPLETED_JOB.completed_at })

  it('saves the whole set, marks it and follows the analysis to its end', async () => {
    const versions = changingVersions()
    let saved = false
    let polls = 0
    let skillFetches = 0
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      ...LIST,
      ...versions.route,
      'GET /api/v1/profile/skills?page_size=200': () => {
        skillFetches += 1
        return page(SKILLS)
      },
      'GET /api/v1/sync/status': () => {
        if (!saved) return statusWith(null)
        polls += 1
        if (polls === 1) return statusWith(analysis(21, 'RUNNING'))
        // Asked to run again meanwhile: the next analysis follows without a pause.
        if (polls === 2) return statusWith(analysis(22, 'PENDING'))
        if (polls === 3) versions.change('profile')
        return statusWith(analysis(22, 'COMPLETED'))
      },
      [EXCLUDED]: () => {
        saved = true
        return json({ repository_ids: [11, 12] })
      },
    })
    renderRoute('/app')
    await choose()
    await userEvent.click(box('tools'))
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('button', { name: 'Choose repositories' })).toHaveFocus()
    expect(marks()).toHaveLength(2)
    const [put] = callsTo(fetchMock, 'PUT', '/api/v1/profile/repositories/excluded')
    expect(JSON.parse(String(put![1]!.body))).toEqual({ repository_ids: [11, 12] })
    expect(await screen.findByText('Analyzing your profile…')).toBeInTheDocument()
    await waitFor(() => expect(skillFetches).toBe(2), { timeout: 8000 })
    expect(polls).toBe(3)
    expect(screen.queryByText('Analyzing your profile…')).not.toBeInTheDocument()
  }, 12_000)

  it('says that an analysis failed', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/sync/status': () => statusWith(analysis(21, 'FAILED')),
    })
    renderRoute('/app')
    expect(await screen.findByText(/your profile could not be updated/i)).toBeInTheDocument()
  })

  it('keeps the draft and reloads the list when a choice is refused', async () => {
    let fetches = 0
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      // A running sync dropped `octocat/tools` after the first load.
      'GET /api/v1/profile/repositories?page_size=100': () =>
        page(fetches++ ? REPOS.slice(1) : REPOS),
      [EXCLUDED]: () => json({ error: { code: 'invalid', message: 'No.' } }, 400),
    })
    renderRoute('/app')
    await choose()
    await userEvent.click(box('course'))
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByText(/could not save your choice/i)).toBeInTheDocument()
    await waitFor(() => expect(screen.getAllByRole('checkbox')).toHaveLength(1))
    expect(box('course')).toBeChecked()
    expect(screen.getByRole('button', { name: 'Save' })).toBeEnabled()
  })
})

describe('choosing contributed projects', () => {
  const PATH = '/api/v1/profile/contributions/excluded'
  const PROJECT = {
    id: 31,
    full_name: 'acme/tool',
    html_url: 'https://github.com/acme/tool',
    description: 'A tool',
    merged_pr_count: 2,
    push_count: 1,
    last_contributed_at: '2026-08-01T00:00:00Z',
    counts_for_profile: true,
  }
  const LIST = {
    'GET /api/v1/profile/contributions?page_size=100': () =>
      page([PROJECT, { ...PROJECT, id: 32, full_name: 'acme/old', push_count: 0 }]),
  }
  const choose = async () =>
    userEvent.click(await screen.findByRole('button', { name: 'Choose contributed projects' }))

  it('lists them with their contributions and saves the set', async () => {
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      ...LIST,
      [`PUT ${PATH}`]: () => json({ repository_ids: [31] }),
    })
    renderRoute('/app')
    const list = await screen.findByRole('list', { name: 'Contributed projects' })
    expect(within(list).getByText('2 merged pull requests · 1 push')).toBeInTheDocument()
    expect(within(list).getByText('2 merged pull requests')).toBeInTheDocument()

    await choose()
    await userEvent.click(screen.getByRole('checkbox', { name: 'Count acme/tool for my profile' }))
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('button', { name: 'Choose contributed projects' })).toHaveFocus()
    expect(within(list).getAllByText('left out of your profile')).toHaveLength(1)
    const [put] = callsTo(fetchMock, 'PUT', PATH)
    expect(JSON.parse(String(put![1]!.body))).toEqual({ repository_ids: [31] })
  })

  it('keeps the draft when saving fails', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      ...LIST,
      [`PUT ${PATH}`]: () => json({ error: { code: 'error', message: 'No.' } }, 500),
    })
    renderRoute('/app')
    await choose()
    const box = screen.getByRole('checkbox', { name: 'Count acme/tool for my profile' })
    await userEvent.click(box)
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))
    expect(await screen.findByText(/could not save your choice/i)).toBeInTheDocument()
    expect(box).not.toBeChecked()
  })

  it('has no section without contributions', async () => {
    mockFetch({ ...ME_ROUTE, ...SYNCED_USER })
    renderRoute('/app')
    await screen.findByRole('button', { name: 'Choose repositories' })
    expect(screen.queryByText(/projects you contributed to/i)).not.toBeInTheDocument()
  })
})

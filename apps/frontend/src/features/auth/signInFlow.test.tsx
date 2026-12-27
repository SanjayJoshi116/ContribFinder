import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  COMPLETED_JOB,
  ME,
  SYNCED_USER,
  callsTo,
  discoveryJob,
  json,
  mockFetch,
  noContent,
  renderRoute,
  unauthenticated,
} from '@/test/render'

import { meQueryKey } from './api'
import { keptPath, signInUrl } from './returnPath'

const ME_ROUTE = { 'GET /api/v1/auth/me': () => json(ME) }
const LOGOUT_OTHERS = '/api/v1/auth/logout-others'

const continueLink = () => screen.findByRole('link', { name: 'Continue with GitHub' })
const signInAgain = { name: 'Sign in with GitHub again' }

const failedSync = (error_code: string) => () =>
  json({
    job: { ...COMPLETED_JOB, id: 2, status: 'FAILED', error_code },
    last_synced_at: COMPLETED_JOB.completed_at,
  })

beforeEach(() => {
  document.cookie = 'csrftoken=test-csrf-token'
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('kept path', () => {
  it.each(['/app/saved', '/app?page=2', '/app/recommendations/12', '/app/search?q=a..b'])(
    'keeps %s',
    (path) => {
      expect(keptPath(path)).toBe(path)
      expect(signInUrl(path)).toBe(`/api/v1/auth/github?next=${encodeURIComponent(path)}`)
    },
  )

  it.each([
    null,
    '',
    '/app',
    '/onboarding',
    '/application',
    'https://evil.example',
    '//evil.example',
    '/app\\evil',
    '/app/../api/v1/auth/me',
    '/app/%2E%2e/api',
    '/app/a\nb',
    `/app/${'a'.repeat(500)}`,
  ])('ignores %j', (path) => {
    expect(keptPath(path)).toBeNull()
    expect(signInUrl(path)).toBe('/api/v1/auth/github')
  })
})

describe('return to the page after sign-in', () => {
  it('keeps the page when the session ends', async () => {
    let signedIn = true
    mockFetch({
      ...SYNCED_USER,
      'GET /api/v1/auth/me': () => (signedIn ? json(ME) : unauthenticated()),
      'GET /api/v1/keyword-search': () => json({ job: null, results: [] }),
    })
    const { router, queryClient } = renderRoute('/app/search')
    await screen.findByRole('heading', { name: 'Find projects by keyword' })

    signedIn = false
    await act(() => queryClient.refetchQueries({ queryKey: meQueryKey }).catch(() => undefined))

    expect(await screen.findByRole('alert')).toHaveTextContent(/session ended/i)
    expect(router.state.location.search).toBe('?auth_error=session_ended&next=%2Fapp%2Fsearch')
    expect(await continueLink()).toHaveAttribute('href', '/api/v1/auth/github?next=%2Fapp%2Fsearch')
  })

  it('keeps a link opened while signed out, without a notice', async () => {
    mockFetch({ 'GET /api/v1/auth/me': unauthenticated })
    renderRoute('/app?page=2')

    expect(await continueLink()).toHaveAttribute(
      'href',
      '/api/v1/auth/github?next=%2Fapp%3Fpage%3D2',
    )
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('still knows the page after a reload or a cancelled sign-in', async () => {
    mockFetch({ 'GET /api/v1/auth/me': unauthenticated })
    renderRoute('/?auth_error=cancelled&next=%2Fapp%2Fsaved')

    expect(await continueLink()).toHaveAttribute('href', '/api/v1/auth/github?next=%2Fapp%2Fsaved')
    expect(screen.getByRole('alert')).toHaveTextContent(/cancelled/i)
  })

  it('sends a signed-in user to the kept page', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/keyword-search': () => json({ job: null, results: [] }),
    })
    const { router } = renderRoute('/?next=%2Fapp%2Fsearch')
    await waitFor(() => expect(router.state.location.pathname).toBe('/app/search'))
  })

  it('ignores a foreign address', async () => {
    mockFetch({ ...ME_ROUTE, ...SYNCED_USER })
    const { router } = renderRoute('/?next=%2F%2Fevil.example')
    await waitFor(() => expect(router.state.location.pathname).toBe('/app'))
  })

  it('keeps no page after logging out on purpose', async () => {
    let signedIn = true
    mockFetch({
      ...SYNCED_USER,
      'GET /api/v1/auth/me': () => (signedIn ? json(ME) : unauthenticated()),
      'GET /api/v1/keyword-search': () => json({ job: null, results: [] }),
      'POST /api/v1/auth/logout': () => {
        signedIn = false
        return noContent()
      },
    })
    const { router } = renderRoute('/app/search')
    await userEvent.click(await screen.findByRole('button', { name: 'Log out' }))

    expect(await continueLink()).toHaveAttribute('href', '/api/v1/auth/github')
    expect(router.state.location.search).toBe('')
  })
})

describe('sign in again on the dashboard', () => {
  it('offers it when the last refresh was refused by GitHub', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/sync/status': failedSync('github_auth_invalid'),
    })
    renderRoute('/app?page=2')
    expect(await screen.findByRole('link', signInAgain)).toHaveAttribute(
      'href',
      '/api/v1/auth/github?next=%2Fapp%3Fpage%3D2',
    )
  })

  it('does not offer it for a rate limit', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/sync/status': failedSync('github_rate_limited'),
    })
    renderRoute('/app')
    expect(await screen.findByText(/last refresh failed/i)).toBeInTheDocument()
    expect(screen.queryByRole('link', signInAgain)).not.toBeInTheDocument()
  })

  it('offers it when a refresh is refused', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'POST /api/v1/profile/sync': () =>
        json({ error: { code: 'github_not_connected', message: 'Connect GitHub.' } }, 409),
    })
    renderRoute('/app')
    await userEvent.click(await screen.findByRole('button', { name: 'Refresh' }))
    expect(await screen.findByRole('link', signInAgain)).toBeInTheDocument()
  })

  it('offers it on the discovery card', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/discovery/status': () =>
        json({
          job: discoveryJob('FAILED', 'github_auth_invalid'),
          last_completed_at: null,
          pool: { total: 0, eligible: 0, awaiting_analysis: 0, ineligible: 0, by_source: {} },
        }),
    })
    renderRoute('/app')
    expect(await screen.findByRole('link', signInAgain)).toBeInTheDocument()
  })
})

describe('sign out other devices', () => {
  const button = () => screen.findByRole('button', { name: 'Sign out other devices' })

  it('says when it worked and stays on the page', async () => {
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      [`POST ${LOGOUT_OTHERS}`]: noContent,
    })
    const { router } = renderRoute('/app/account')
    await userEvent.click(await button())

    expect(await screen.findByText('Your other devices are signed out.')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/app/account')
    const [, init] = callsTo(fetchMock, 'POST', LOGOUT_OTHERS)[0]!
    expect(new Headers(init!.headers).get('X-CSRFToken')).toBe('test-csrf-token')
  })

  it('ignores the 401 of a request sent with the replaced cookie', async () => {
    let replaced = false
    const rendered: Partial<ReturnType<typeof renderRoute>> = {}
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/auth/me': () => (replaced ? unauthenticated() : json(ME)),
      [`POST ${LOGOUT_OTHERS}`]: async () => {
        replaced = true
        await rendered.queryClient!.refetchQueries({ queryKey: meQueryKey })
        replaced = false
        return noContent()
      },
    })
    Object.assign(rendered, renderRoute('/app/account'))
    await userEvent.click(await button())

    expect(await screen.findByText('Your other devices are signed out.')).toBeInTheDocument()
    expect(rendered.router!.state.location.pathname).toBe('/app/account')
    expect(screen.queryByText(/session ended/i)).not.toBeInTheDocument()
  })

  it('aborts what is still in flight: its answer would delete the new cookie', async () => {
    let replaced = false
    let late: AbortSignal | null | undefined
    const rendered: Partial<ReturnType<typeof renderRoute>> = {}
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/auth/me': (init) => {
        if (!replaced) return json(ME)
        replaced = false
        late = init?.signal
        return new Promise<Response>(() => undefined)
      },
      [`POST ${LOGOUT_OTHERS}`]: () => {
        replaced = true
        void rendered.queryClient!.refetchQueries({ queryKey: meQueryKey })
        return noContent()
      },
    })
    Object.assign(rendered, renderRoute('/app/account'))
    await userEvent.click(await button())

    expect(await screen.findByText('Your other devices are signed out.')).toBeInTheDocument()
    expect(late?.aborted).toBe(true)
  })

  it('still notices when this session ends afterwards', async () => {
    let signedIn = true
    mockFetch({
      ...SYNCED_USER,
      'GET /api/v1/auth/me': () => (signedIn ? json(ME) : unauthenticated()),
      [`POST ${LOGOUT_OTHERS}`]: () => {
        signedIn = false
        return noContent()
      },
    })
    renderRoute('/app/account')
    await userEvent.click(await button())

    expect(await screen.findByRole('alert')).toHaveTextContent(/session ended/i)
  })

  it('says when it failed and can be used again', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      [`POST ${LOGOUT_OTHERS}`]: () =>
        json({ error: { code: 'server_error', message: 'Broken.' } }, 500),
    })
    renderRoute('/app/account')
    await userEvent.click(await button())

    expect(await screen.findByText(/could not be signed out/i)).toBeInTheDocument()
    expect(await button()).toBeEnabled()
  })

  it('waits for another account action', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      [`POST ${LOGOUT_OTHERS}`]: () => new Promise<Response>(() => undefined),
    })
    renderRoute('/app/account')
    await userEvent.click(await button())

    await waitFor(() => expect(screen.getByRole('button', { name: 'Log out' })).toBeDisabled())
    expect(screen.getByRole('button', { name: 'Delete account' })).toBeDisabled()
  })
})

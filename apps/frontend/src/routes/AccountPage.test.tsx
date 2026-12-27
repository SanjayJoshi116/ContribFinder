import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  COMPLETED_JOB,
  ME,
  SYNCED_USER,
  callsTo,
  json,
  mockFetch,
  noContent,
  renderRoute,
  unauthenticated,
} from '@/test/render'

const ME_ROUTE = { 'GET /api/v1/auth/me': () => json(ME) }
const CONTROLS = [
  'Disconnect GitHub',
  'Sign out other devices',
  'Delete GitHub data',
  'Delete account',
]

const openAccount = async () =>
  userEvent.click(await screen.findByRole('link', { name: 'Account' }))

const expectControls = async () => {
  expect(await screen.findByRole('heading', { name: 'Account', level: 1 })).toBeInTheDocument()
  for (const name of CONTROLS) expect(screen.getByRole('button', { name })).toBeEnabled()
}

beforeEach(() => {
  document.cookie = 'csrftoken=test-csrf-token'
})

afterEach(() => {
  vi.unstubAllGlobals()
  document.cookie = 'csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT'
})

describe('account page', () => {
  it('holds the controls, which the dashboard does not repeat', async () => {
    mockFetch({ ...ME_ROUTE, ...SYNCED_USER })
    renderRoute('/app')
    await screen.findByRole('heading', { name: /welcome/i })
    for (const name of CONTROLS)
      expect(screen.queryByRole('button', { name })).not.toBeInTheDocument()

    await openAccount()

    await expectControls()
    expect(screen.getByText(/connected as/i)).toHaveTextContent('Connected as octocat')
  })

  it('opens from onboarding when the first sync failed', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: { ...COMPLETED_JOB, status: 'FAILED', error_code: 'github_unavailable' },
          last_synced_at: null,
        }),
    })
    const { router } = renderRoute('/onboarding')
    await screen.findByRole('button', { name: 'Try again' })

    await openAccount()

    await expectControls()
    expect(router.state.location.pathname).toBe('/app/account')
  })

  it('stays reachable after the GitHub data is deleted', async () => {
    let deleted = false
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/sync/status': (init) =>
        deleted
          ? json({ job: null, last_synced_at: null })
          : SYNCED_USER['GET /api/v1/sync/status']!(init),
      'DELETE /api/v1/profile/github-data': () => {
        deleted = true
        return noContent()
      },
    })
    const { router } = renderRoute('/app/account')
    await userEvent.click(await screen.findByRole('button', { name: 'Delete GitHub data' }))
    await userEvent.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', { name: 'Delete data' }),
    )
    await waitFor(() => expect(router.state.location.pathname).toBe('/onboarding'))

    await openAccount()

    await expectControls()
    expect(router.state.location.pathname).toBe('/app/account')
  })

  it('deletes the account of a user who never completed a sync', async () => {
    let signedIn = true
    const fetchMock = mockFetch({
      'GET /api/v1/auth/me': () => (signedIn ? json(ME) : unauthenticated()),
      'GET /api/v1/sync/status': () => json({ job: null, last_synced_at: null }),
      'DELETE /api/v1/auth/account': () => {
        signedIn = false
        return noContent()
      },
    })
    const { router } = renderRoute('/onboarding')
    await openAccount()
    await userEvent.click(await screen.findByRole('button', { name: 'Delete account' }))
    await userEvent.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', {
        name: 'Delete account',
      }),
    )

    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
    expect(callsTo(fetchMock, 'DELETE', '/api/v1/auth/account')).toHaveLength(1)
  })

  it('asks for no profile or sync data', async () => {
    const fetchMock = mockFetch(ME_ROUTE)
    renderRoute('/app/account')
    await expectControls()
    expect(callsTo(fetchMock, 'GET', '/api/v1/sync/status')).toHaveLength(0)
  })

  it('sends a signed-out visitor to sign-in, with the way back', async () => {
    mockFetch({ 'GET /api/v1/auth/me': unauthenticated })
    renderRoute('/app/account')
    expect(await screen.findByRole('link', { name: 'Continue with GitHub' })).toHaveAttribute(
      'href',
      '/api/v1/auth/github?next=%2Fapp%2Faccount',
    )
  })
})

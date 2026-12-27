import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ME, json, mockFetch, renderRoute, unauthenticated } from '@/test/render'

const heading = { name: /sample: matches for a made-up developer/i }

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('sample page', () => {
  it('opens from the sign-in page and offers sign-in', async () => {
    mockFetch({ 'GET /api/v1/auth/me': unauthenticated })
    renderRoute('/')
    await userEvent.click(await screen.findByRole('link', { name: 'See a sample' }))

    expect(screen.getByRole('heading', heading)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Continue with GitHub' })).toHaveAttribute(
      'href',
      '/api/v1/auth/github',
    )
  })

  it('shows matches of different strengths with reasons, and no number as a score', () => {
    mockFetch({})
    renderRoute('/sample')
    for (const label of ['Strong match', 'Good match', 'Partial match'])
      expect(screen.getAllByText(label).length).toBeGreaterThan(0)
    const cards = screen.getAllByRole('article')
    expect(cards).toHaveLength(5)
    for (const card of cards)
      expect(
        within(within(card).getByRole('list', { name: 'Why it matches' })).getAllByRole('listitem')
          .length,
      ).toBeGreaterThan(0)
    expect(document.body).not.toHaveTextContent('%')
  })

  it('says the projects are made up and offers nothing to do with them', () => {
    mockFetch({})
    renderRoute('/sample')
    expect(screen.getByText(/the projects are made up too/i)).toBeInTheDocument()
    for (const card of screen.getAllByRole('article')) {
      expect(within(card).queryByRole('link')).not.toBeInTheDocument()
      expect(within(card).queryByRole('button')).not.toBeInTheDocument()
    }
  })

  it('asks the server for nothing, signed in or not', () => {
    const fetchMock = mockFetch({ 'GET /api/v1/auth/me': () => json(ME) })
    const { router } = renderRoute('/sample')
    expect(screen.getByRole('heading', heading)).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/sample')
    expect(fetchMock).not.toHaveBeenCalled()
  })
})

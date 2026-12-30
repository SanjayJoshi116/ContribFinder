import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, MemoryRouter, RouterProvider } from 'react-router'
import { describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/api/client'
import { formatDate, formatDateTime, formatRelative, formatTime } from '@/lib/format'

import { ExternalLink } from './ExternalLink'
import { DetailLoaded, Loaded } from './Loaded'
import { RouteError } from './RouteError'

describe('format', () => {
  it('shows an unreadable time as Unknown', () => {
    expect(formatDate('nope')).toBe('Unknown')
    expect(formatDateTime('nope')).toBe('Unknown')
    expect(formatTime('nope')).toBe('Unknown')
    expect(formatRelative('nope')).toBe('Unknown')
    expect(formatDate('2026-11-03T14:05:00Z')).not.toBe('Unknown')
  })
})

describe('RouteError', () => {
  function Broken(): never {
    throw new Error('secret internals')
  }

  it('replaces a page that throws while rendering', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    try {
      const router = createMemoryRouter(
        [{ errorElement: <RouteError />, children: [{ path: '/app', element: <Broken /> }] }],
        { initialEntries: ['/app'] },
      )
      render(<RouterProvider router={router} />)

      expect(
        await screen.findByRole('heading', { level: 1, name: 'Something went wrong' }),
      ).toBeInTheDocument()
      expect(screen.getByRole('button', { name: 'Reload' })).toBeInTheDocument()
      expect(screen.getByRole('link', { name: 'Back to your dashboard' })).toHaveAttribute(
        'href',
        '/app',
      )
      expect(screen.queryByText(/secret internals/)).not.toBeInTheDocument()
    } finally {
      vi.restoreAllMocks()
    }
  })
})

describe('Loaded', () => {
  const show = (query: { data: string | undefined; isError: boolean; isFetching?: boolean }) =>
    render(
      <Loaded query={query} failed={<p>Failed</p>}>
        {(data) => <p>{data}</p>}
      </Loaded>,
    )

  it('shows loading while a failed first load is retried', () => {
    show({ data: undefined, isError: true, isFetching: true })
    expect(screen.getByRole('status')).toHaveTextContent('Loading…')
    expect(screen.queryByText('Failed')).not.toBeInTheDocument()
  })

  it('shows the failure once the retry is over, and data over a failed refetch', () => {
    const { unmount } = show({ data: undefined, isError: true, isFetching: false })
    expect(screen.getByText('Failed')).toBeInTheDocument()
    unmount()
    show({ data: 'kept', isError: true, isFetching: false })
    expect(screen.getByText('kept')).toBeInTheDocument()
  })
})

describe('error number', () => {
  const numbered = new ApiError(500, 'server_error', 'x', { error_id: '3f9a1c07' })
  const failed = { data: undefined, isError: true, isFetching: false }

  it('is shown with the failure of a first load', () => {
    render(
      <Loaded query={{ ...failed, error: numbered }} failed={<p>Failed</p>}>
        {() => null}
      </Loaded>,
    )
    expect(screen.getByText('Failed')).toBeInTheDocument()
    expect(screen.getByText('Error number: 3f9a1c07')).toBeInTheDocument()
  })

  it.each([
    ['a server error without a number', new ApiError(500, 'server_error', 'x')],
    ['a server error without the envelope', new ApiError(503, 'http_error', 'x')],
    ['no response', new ApiError(0, 'network_error', 'x')],
  ])('is not shown for %s', (_, error) => {
    render(
      <Loaded query={{ ...failed, error }} failed={<p>Failed</p>}>
        {() => null}
      </Loaded>,
    )
    expect(screen.getByText('Failed')).toBeInTheDocument()
    expect(screen.queryByText(/Error number/)).not.toBeInTheDocument()
  })

  it('is not shown over data that a failed refetch kept', () => {
    render(
      <Loaded query={{ ...failed, data: 'kept', error: numbered }} failed={<p>Failed</p>}>
        {(data) => <p>{data}</p>}
      </Loaded>,
    )
    expect(screen.getByText('kept')).toBeInTheDocument()
    expect(screen.queryByText(/Error number/)).not.toBeInTheDocument()
  })

  it('is shown on a detail page until a retry succeeds', async () => {
    const refetch = vi.fn()
    const page = (query: {
      data: string | undefined
      isError: boolean
      error: ApiError | null
    }) => (
      <MemoryRouter>
        <DetailLoaded query={{ ...query, isFetching: false, refetch }} gone="Gone" failed="Failed">
          {(data) => <p>{data}</p>}
        </DetailLoaded>
      </MemoryRouter>
    )
    const { rerender } = render(page({ data: undefined, isError: true, error: numbered }))
    expect(screen.getByText('Error number: 3f9a1c07')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(refetch).toHaveBeenCalledOnce()
    rerender(page({ data: 'loaded', isError: false, error: null }))
    expect(screen.getByText('loaded')).toBeInTheDocument()
    expect(screen.queryByText(/Error number/)).not.toBeInTheDocument()
  })
})

describe('ExternalLink onOpen', () => {
  it('calls onOpen without arguments', async () => {
    const onOpen = vi.fn()
    render(
      <ExternalLink href="https://github.com/a/b" onOpen={onOpen}>
        GitHub
      </ExternalLink>,
    )
    const link = screen.getByRole('link', { name: 'GitHub' })
    link.addEventListener('click', (event) => event.preventDefault())
    await userEvent.click(link)
    expect(onOpen).toHaveBeenCalledWith()
  })
})

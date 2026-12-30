import { act, fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { formatDate } from '@/lib/format'
import { ME, SKILLS, callsTo, json, mockFetch, noContent, page, renderRoute } from '@/test/render'

const ME_ROUTE = { 'GET /api/v1/auth/me': () => json(ME) }

/** Lets the query cache notify its observers (TanStack batches on a timer). */
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 50)))

const ISSUE = {
  id: 31,
  github: {
    repository_full_name: 'encode/httpx',
    number: 12,
    title: 'Fix typo in the Django guide',
    body: '<img src=x onerror="alert(1)"> Steps:\n1. Open the **guide**',
    labels: ['good first issue', 'kind/docs'],
    state: 'open',
    comments: 2,
    created_at: '2026-09-20T10:00:00Z',
    updated_at: '2026-09-28T10:00:00Z',
    url: 'https://github.com/encode/httpx/issues/12',
    open_pull_request_updated_at: null as string | null,
    opened_by_project: false,
    offered_at: null as string | null,
  },
  project: {
    contributing_url: '',
    setup: { ci: true, tests: null, dev_environment: false, docker_compose: null },
  },
  analysis: {
    labels: ['good_first_issue', 'documentation'],
    contribution_type: 'documentation',
    contribution_type_evidence: { by: 'label', value: 'documentation', taxonomy: '2026.10.1' },
    difficulty: 'beginner',
    difficulty_evidence: {
      signals: [
        { signal: 'label', vote: 'beginner', value: 'good first issue' },
        { signal: 'body_length', vote: 'beginner', value: 58 },
        { signal: 'technology_count', vote: 'beginner', value: 1 },
        { signal: 'contribution_type', vote: 'beginner', value: 'documentation' },
        { signal: 'comments', vote: null, value: 2 },
      ],
      votes: { beginner: 4, intermediate: 0, advanced: 0 },
    },
    technologies: [
      { slug: 'django', name: 'Django', source: 'title', matched: true },
      { slug: 'react', name: 'React', source: 'body', matched: false },
    ],
    reasons: [
      { type: 'technology', text: 'Mentions Django, which you use', detail: {} },
      { type: 'difficulty', text: 'Estimated beginner-level: a good fit', detail: {} },
      { type: 'approachability', text: 'Labeled "good first issue"', detail: {} },
    ],
    recommendation: { id: 7, repository_full_name: 'encode/httpx', match_label: 'strong' },
  },
}

const UNKNOWN = {
  ...ISSUE,
  analysis: {
    ...ISSUE.analysis,
    contribution_type: 'unknown',
    contribution_type_evidence: {},
    difficulty: 'unknown',
    difficulty_evidence: {
      signals: [{ signal: 'label', vote: 'beginner', value: 'good first issue' }],
      votes: { beginner: 1, intermediate: 0, advanced: 0 },
    },
  },
}

beforeEach(() => {
  document.cookie = 'csrftoken=test-csrf-token'
})

afterEach(() => {
  vi.unstubAllGlobals()
})

const LIST_ITEM = {
  id: 31,
  number: 12,
  title: 'Fix typo in the Django guide',
  url: 'https://github.com/encode/httpx/issues/12',
  labels: ['good_first_issue', 'documentation'],
  contribution_type: 'documentation',
  difficulty: 'unknown',
  open_pull_request_updated_at: null,
  offered_at: '2026-12-16T10:00:00Z',
  opened_by_project: true,
  reasons: [{ type: 'technology', text: 'Mentions Django, which you use', detail: {} }],
  recommendation: { id: 7, repository_full_name: 'encode/httpx', match_label: 'strong' },
}

const listPage = (results: unknown[], links: { next?: string; previous?: string } = {}) =>
  json({ count: results.length, next: null, previous: null, ...links, results })

describe('issue list page', () => {
  it('lists issues with their project and leads back with its filters', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues': () => listPage([LIST_ITEM]),
      'GET /api/v1/issues?contribution_type=documentation': () => listPage([LIST_ITEM]),
      'GET /api/v1/issues/31': () => json(ISSUE),
    })
    const user = userEvent.setup()
    const { router } = renderRoute('/app/issues')

    const item = await screen.findByRole('listitem')
    expect(within(item).getByRole('link', { name: 'encode/httpx' })).toHaveAttribute(
      'href',
      '/app/recommendations/7',
    )
    expect(item).toHaveTextContent('Type: Documentation')
    expect(item).not.toHaveTextContent('Difficulty')
    expect(item).toHaveTextContent('Opened by the project')
    expect(item).toHaveTextContent('Somebody offered to work on this on')

    await user.selectOptions(
      screen.getByRole('combobox', { name: 'Contribution type' }),
      'documentation',
    )
    await waitFor(() =>
      expect(router.state.location.search).toBe('?contribution_type=documentation'),
    )
    await user.click(await screen.findByRole('link', { name: '#12 Fix typo in the Django guide' }))

    expect(await screen.findByRole('link', { name: 'About this project' })).toHaveAttribute(
      'href',
      '/app/recommendations/7',
    )
    await user.click(screen.getByRole('link', { name: '← Back to issues' }))
    expect(router.state.location.pathname + router.state.location.search).toBe(
      '/app/issues?contribution_type=documentation',
    )
  })

  it('says when no issue fits the filters and clears them', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues': () => listPage([LIST_ITEM]),
      'GET /api/v1/issues?label=help_wanted': () => listPage([]),
    })
    renderRoute('/app/issues?label=help_wanted')

    expect(await screen.findByText('No issue fits these filters.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Clear filters' }))
    expect(await screen.findByRole('listitem')).toBeInTheDocument()
  })

  it('says when there are no issues at all', async () => {
    mockFetch({ ...ME_ROUTE, 'GET /api/v1/issues': () => listPage([]) })
    renderRoute('/app/issues')
    expect(await screen.findByText(/No open issue that fits you was found/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'recommended projects' })).toHaveAttribute(
      'href',
      '/app',
    )
  })

  it('keeps the filter and page of the address', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues?label=help_wanted&page=2': () => listPage([LIST_ITEM], { previous: 'x' }),
    })
    renderRoute('/app/issues?label=help_wanted&page=2')
    expect(await screen.findByText('Page 2')).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Label' })).toHaveValue('help_wanted')
  })

  it('offers no markup as a technology', async () => {
    const html = { ...SKILLS[0]!, skill: { ...SKILLS[0]!.skill, slug: 'html', name: 'HTML' } }
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues': () => listPage([LIST_ITEM]),
      'GET /api/v1/profile/skills?page_size=200': () => page([...SKILLS, html]),
    })
    renderRoute('/app/issues')
    const select = await screen.findByRole('combobox', { name: 'Technology' })
    expect(
      await within(select).findByRole('option', { name: SKILLS[0]!.skill.name }),
    ).toBeInTheDocument()
    expect(within(select).queryByRole('option', { name: 'HTML' })).not.toBeInTheDocument()
  })

  it('moves from a page past the end to the first', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues': () => listPage([LIST_ITEM]),
      'GET /api/v1/issues?page=9': () =>
        json({ error: { code: 'not_found', message: 'Invalid page.' } }, 404),
    })
    const { router } = renderRoute('/app/issues?page=9')
    expect(await screen.findByRole('listitem')).toBeInTheDocument()
    expect(router.state.location.search).toBe('')
  })
})

describe('issue detail page', () => {
  it('shows an offer, the guide and the setup facts', async () => {
    const issue = {
      ...ISSUE,
      github: { ...ISSUE.github, offered_at: '2026-12-16T10:00:00Z' },
      project: { ...ISSUE.project, contributing_url: 'https://github.com/encode/httpx/guide' },
    }
    mockFetch({ ...ME_ROUTE, 'GET /api/v1/issues/31': () => json(issue) })
    renderRoute('/app/issues/31')

    expect(
      await screen.findByText(
        `Somebody offered to work on this on ${formatDate('2026-12-16T10:00:00Z')}`,
      ),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Read the contributing guide/ })).toHaveAttribute(
      'href',
      'https://github.com/encode/httpx/guide',
    )
    const github = screen.getByRole('region', { name: 'From GitHub' })
    expect(within(github).getByText('Found')).toBeInTheDocument()
    expect(within(github).getByText('Not found')).toBeInTheDocument()
    expect(within(github).getAllByText('Not available')).toHaveLength(2)
  })

  it('says nothing about offers or a guide when none is known', async () => {
    mockFetch({ ...ME_ROUTE, 'GET /api/v1/issues/31': () => json(ISSUE) })
    renderRoute('/app/issues/31')
    await screen.findByRole('heading', { level: 1 })
    expect(screen.queryByText(/offered to work/)).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /contributing guide/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'About this project' })).not.toBeInTheDocument()
  })

  it.each([true, false])('says when the project opened the issue (%s)', async (opened) => {
    const issue = { ...ISSUE, github: { ...ISSUE.github, opened_by_project: opened } }
    mockFetch({ ...ME_ROUTE, 'GET /api/v1/issues/31': () => json(issue) })
    renderRoute('/app/issues/31')

    await screen.findByRole('heading', { level: 1 })
    expect(screen.queryAllByText('Opened by the project')).toHaveLength(opened ? 1 : 0)
  })

  it('separates GitHub data from ContribFinder analysis', async () => {
    mockFetch({ ...ME_ROUTE, 'GET /api/v1/issues/31': () => json(ISSUE) })
    renderRoute('/app/issues/31')

    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent(
      'Fix typo in the Django guide',
    )
    expect(screen.getByText('encode/httpx #12')).toBeInTheDocument()

    const github = screen.getByRole('region', { name: 'From GitHub' })
    const labels = within(github).getByRole('list', { name: 'Labels' })
    expect(within(labels).getByText('kind/docs')).toBeInTheDocument()
    expect(within(github).getByText('Open')).toBeInTheDocument()

    const analysis = screen.getByRole('region', { name: 'ContribFinder analysis' })
    expect(within(analysis).getByText('Documentation')).toBeInTheDocument()
    expect(within(analysis).getByText('From a documentation label')).toBeInTheDocument()
    expect(within(analysis).getByText('Beginner (estimated)')).toBeInTheDocument()
    expect(
      within(analysis).getByText(
        'Based on: Label "good first issue", Short description, Mentions one technology, Documentation work',
      ),
    ).toBeInTheDocument()
    expect(within(analysis).getByText('Mentions Django, which you use')).toBeInTheDocument()
    const technologies = within(analysis).getByRole('list', { name: 'Technologies' })
    expect(within(technologies).getByText(/in your profile/)).toBeInTheDocument()
    expect(within(github).queryByText('Mentions Django, which you use')).not.toBeInTheDocument()

    expect(screen.getByRole('link', { name: '← Back to encode/httpx' })).toHaveAttribute(
      'href',
      '/app/recommendations/7',
    )
    expect(document.body.textContent).not.toMatch(/%/)
  })

  it('shows the description as plain text, never as HTML', async () => {
    mockFetch({ ...ME_ROUTE, 'GET /api/v1/issues/31': () => json(ISSUE) })
    renderRoute('/app/issues/31')

    const body = await screen.findByTestId('issue-body')
    expect(body.textContent).toBe(ISSUE.github.body)
    expect(body.querySelector('img')).toBeNull()
    expect(body.querySelector('strong')).toBeNull()
    expect(document.querySelector('img[src="x"]')).toBeNull()
  })

  it('shows unknown analysis as not enough evidence', async () => {
    mockFetch({ ...ME_ROUTE, 'GET /api/v1/issues/31': () => json(UNKNOWN) })
    renderRoute('/app/issues/31')

    const analysis = await screen.findByRole('region', { name: 'ContribFinder analysis' })
    expect(within(analysis).getAllByText('Not enough evidence')).toHaveLength(2)
    expect(within(analysis).queryByText(/Based on/)).not.toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('records opened_issue with the issue id when the GitHub link is followed', async () => {
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues/31': () => json(ISSUE),
      'POST /api/v1/recommendations/7/feedback': () => noContent(),
    })
    renderRoute('/app/issues/31')

    const link = await screen.findByRole('link', { name: 'Open on GitHub' })
    expect(link).toHaveAttribute('href', 'https://github.com/encode/httpx/issues/12')
    expect(link).toHaveAttribute('rel', 'noopener noreferrer')
    await userEvent.click(link)

    await waitFor(() =>
      expect(
        fetchMock.mock.calls.filter(([url]) => url === '/api/v1/recommendations/7/feedback'),
      ).toHaveLength(1),
    )
    const [, init] = fetchMock.mock.calls.find(
      ([url]) => url === '/api/v1/recommendations/7/feedback',
    )!
    expect(JSON.parse(String(init!.body))).toEqual({ action: 'opened_issue', issue_id: 31 })
    expect(init!.keepalive).toBe(true)
  })

  it.each(['2026-12-24T10:00:00Z', null])(
    'says when an open pull request mentions the issue: %s',
    async (updatedAt) => {
      const issue = {
        ...ISSUE,
        github: { ...ISSUE.github, open_pull_request_updated_at: updatedAt },
      }
      mockFetch({ ...ME_ROUTE, 'GET /api/v1/issues/31': () => json(issue) })
      renderRoute('/app/issues/31')

      await screen.findByRole('heading', { level: 1 })
      const notes = screen.queryAllByText(/An open pull request already mentions this issue/)
      expect(notes).toHaveLength(updatedAt ? 1 : 0)
      if (updatedAt) expect(notes[0]).toHaveTextContent(formatDate(updatedAt))
    },
  )

  it('says when an issue mentions no technology', async () => {
    const plain = { ...ISSUE, analysis: { ...ISSUE.analysis, technologies: [] } }
    mockFetch({ ...ME_ROUTE, 'GET /api/v1/issues/31': () => json(plain) })
    renderRoute('/app/issues/31')

    const analysis = await screen.findByRole('region', { name: 'ContribFinder analysis' })
    expect(within(analysis).getByText('No technologies mentioned')).toBeInTheDocument()
  })

  it('records opened_issue for a middle click on the GitHub link', async () => {
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues/31': () => json(ISSUE),
      'POST /api/v1/recommendations/7/feedback': () => noContent(),
    })
    renderRoute('/app/issues/31')

    const link = await screen.findByRole('link', { name: 'Open on GitHub' })
    fireEvent(link, new MouseEvent('auxclick', { bubbles: true, button: 1 }))

    await waitFor(() =>
      expect(
        fetchMock.mock.calls.filter(([url]) => url === '/api/v1/recommendations/7/feedback'),
      ).toHaveLength(1),
    )
  })

  it('records opening the contributing guide as opening the project', async () => {
    const issue = { ...ISSUE, project: { ...ISSUE.project, contributing_url: 'https://x.test/g' } }
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues/31': () => json(issue),
      'POST /api/v1/recommendations/7/feedback': () => noContent(),
    })
    renderRoute('/app/issues/31')

    const link = await screen.findByRole('link', { name: 'Read the contributing guide' })
    fireEvent(link, new MouseEvent('auxclick', { bubbles: true, button: 1 }))

    await waitFor(() => {
      const posts = callsTo(fetchMock, 'POST', '/api/v1/recommendations/7/feedback')
      expect(posts.map(([, init]) => JSON.parse(String(init!.body)))).toEqual([
        { action: 'opened_repository' },
      ])
    })
  })

  it('keeps the issue shown when a refetch fails', async () => {
    let fail = false
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues/31': () =>
        fail ? json({ error: { code: 'unavailable', message: 'Down.' } }, 503) : json(ISSUE),
    })
    const { queryClient } = renderRoute('/app/issues/31')
    expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument()

    fail = true
    await act(() => queryClient.refetchQueries({ queryKey: ['profile', 'issues', 31] }))
    await settle()

    expect(queryClient.getQueryState(['profile', 'issues', 31])?.status).toBe('error')
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(ISSUE.github.title)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('ends the page when a refetch says the issue is gone', async () => {
    let gone = false
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues/31': () =>
        gone ? json({ error: { code: 'not_found', message: 'Not found.' } }, 404) : json(ISSUE),
    })
    const { queryClient } = renderRoute('/app/issues/31')
    expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument()

    gone = true
    await act(() => queryClient.refetchQueries({ queryKey: ['profile', 'issues', 31] }))

    // The dead end replaces the page during the visit: focus moves to its heading (CMP-8).
    const heading = await screen.findByRole('heading', {
      level: 1,
      name: /no longer among your relevant issues/,
    })
    expect(heading).toHaveFocus()
  })

  it('explains an issue that is no longer relevant', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/issues/31': () =>
        json({ error: { code: 'not_found', message: 'Not found.' } }, 404),
    })
    renderRoute('/app/issues/31')
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent(
      /no longer among your relevant issues/,
    )
    expect(screen.getByRole('link', { name: 'Back to your dashboard' })).toHaveAttribute(
      'href',
      '/app',
    )
  })
})

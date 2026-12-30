import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  COMPLETED_JOB,
  ME,
  callsTo,
  json,
  minutesAhead,
  mockFetch,
  noContent,
  renderRoute,
} from '@/test/render'

const URL = '/api/v1/keyword-search'
const ME_ROUTE = { 'GET /api/v1/auth/me': () => json(ME) }

function job(status: string, extra: Record<string, unknown> = {}) {
  return {
    ...COMPLETED_JOB,
    id: 5,
    job_type: 'keyword_search',
    status,
    steps: { search: 'pending', analysis: 'pending', ranking: 'pending' },
    ...extra,
  }
}

const NEVER = {
  job: null,
  keyword: null,
  started_at: null,
  analyzed_count: 0,
  left_out_count: 0,
  unchecked_count: 0,
  incomplete: false,
  outcome: null,
  hidden_count: 0,
  results: [],
}

const RESULT = {
  repository_id: 201,
  repository: {
    full_name: 'lark-parser/lark',
    owner: 'lark-parser',
    name: 'lark',
    description: 'A parsing toolkit.',
    html_url: 'https://github.com/lark-parser/lark',
    primary_language: 'Python',
    stars: 5000,
    topics: ['parser'],
    license: 'MIT',
  },
  match_label: 'good',
  technologies: [{ slug: 'python', name: 'Python', category: 'language', matched: true }],
  reasons: [{ type: 'skill', text: 'Shares Python with your profile', detail: {} }],
  activity_label: 'recently_active',
  relevant_issue_count: 2,
  issues: [],
  saved: false,
}

const search = (jobFields: object, extra: Record<string, unknown> = {}) => ({
  ...NEVER,
  job: jobFields,
  keyword: 'parser',
  started_at: '2026-12-25T10:00:00Z',
  ...extra,
})

const DONE = search(job('COMPLETED'), { analyzed_count: 13, left_out_count: 12, results: [RESULT] })

const refused = (status: number, code: string, message: string, retryAfter?: string) =>
  new Response(JSON.stringify({ error: { code, message } }), {
    status,
    headers: {
      'Content-Type': 'application/json',
      ...(retryAfter ? { 'Retry-After': retryAfter } : {}),
    },
  })

beforeEach(() => {
  document.cookie = 'csrftoken=test-csrf-token'
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('search page', () => {
  it('starts a search, follows its steps and shows the results without a reload', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    let answer: unknown = NEVER
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () => json(answer),
      [`POST ${URL}`]: () => {
        answer = search(job('RUNNING', { steps: { search: 'done', analysis: 'running' } }))
        return json(job('PENDING'), 202)
      },
    })
    renderRoute('/app/search')
    expect(await screen.findByText('You have not searched yet.')).toBeInTheDocument()

    await user.type(screen.getByRole('searchbox', { name: 'Keyword or project' }), ' parser ')
    await user.click(screen.getByRole('button', { name: 'Search' }))

    expect(await screen.findByText('Starting the search…')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Search' })).toBeDisabled()
    const [[, init]] = callsTo(fetchMock, 'POST', URL) as [[unknown, RequestInit]]
    expect(JSON.parse(String(init.body))).toEqual({ keyword: 'parser' })

    await vi.advanceTimersByTimeAsync(2100)
    expect(await screen.findByText(/^Analyzing the projects found/)).toBeInTheDocument()

    answer = DONE
    await vi.advanceTimersByTimeAsync(2100)
    const card = await screen.findByRole('article', { name: 'lark-parser/lark' })
    expect(within(card).getByText('Good match')).toBeInTheDocument()
    expect(within(card).getByText('Shares Python with your profile')).toBeInTheDocument()
    expect(within(card).getByText('Recently active')).toBeInTheDocument()
    expect(within(card).getByText('2 relevant issues')).toBeInTheDocument()
    expect(within(card).getByRole('link', { name: 'Open on GitHub' })).toHaveAttribute(
      'href',
      'https://github.com/lark-parser/lark',
    )
    expect(screen.getByRole('status')).toHaveTextContent(
      '1 project for “parser” matches your profile. 12 projects found on GitHub were left out',
    )
    expect(screen.getByRole('main').textContent).not.toMatch(/%/)
    expect(screen.getByRole('button', { name: 'Search' })).toBeEnabled()
  })

  it('says the number of issues once, without a link', async () => {
    const text = '2 open issues mention technologies you use'
    const result = {
      ...RESULT,
      reasons: [...RESULT.reasons, { type: 'issue_availability', text, detail: {} }],
    }
    mockFetch({ ...ME_ROUTE, [`GET ${URL}`]: () => json({ ...DONE, results: [result] }) })
    renderRoute('/app/search')

    const card = await screen.findByRole('article', { name: 'lark-parser/lark' })
    expect(within(card).getByText(text)).toBeInTheDocument()
    expect(within(card).queryByRole('link', { name: text })).not.toBeInTheDocument()
    expect(within(card).queryByText('2 relevant issues')).not.toBeInTheDocument()
  })

  it('lists the relevant issues of a result on request', async () => {
    const issues = [
      {
        number: 12,
        title: 'Crash on empty input',
        contribution_type: 'bug_fix',
        url: 'https://github.com/lark-parser/lark/issues/12',
      },
    ]
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () => json({ ...DONE, results: [{ ...RESULT, issues }] }),
    })
    renderRoute('/app/search')

    // One of the two was closed since: only what is listed is counted.
    const summary = await screen.findByText('1 relevant issue')
    expect(screen.queryByText('2 relevant issues')).not.toBeInTheDocument()
    await userEvent.click(summary)
    expect(screen.getByRole('link', { name: 'Crash on empty input' })).toHaveAttribute(
      'href',
      issues[0]!.url,
    )
    expect(screen.getByText('#12 · Bug fix')).toBeInTheDocument()
  })

  it('saves a result and removes it again', async () => {
    let saved = false
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () => json({ ...DONE, results: [{ ...RESULT, saved }] }),
      'POST /api/v1/saved/201': () => {
        saved = true
        return json({ saved: true })
      },
      'DELETE /api/v1/saved/201': () => {
        saved = false
        return noContent()
      },
    })
    renderRoute('/app/search')

    await userEvent.click(await screen.findByRole('button', { name: 'Save' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Saved' }))
    expect(await screen.findByRole('button', { name: 'Save' })).toBeEnabled()
    expect(callsTo(fetchMock, 'POST', '/api/v1/saved/201')).toHaveLength(1)
    expect(callsTo(fetchMock, 'DELETE', '/api/v1/saved/201')).toHaveLength(1)
  })

  it('hides a result with a reason and brings it back with Undo', async () => {
    let hidden = false
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () =>
        json(hidden ? { ...DONE, results: [], hidden_count: 1 } : { ...DONE, hidden_count: 0 }),
      'POST /api/v1/dismissed/201': () => {
        hidden = true
        return noContent()
      },
      'PATCH /api/v1/dismissed/201': () => noContent(),
      'DELETE /api/v1/dismissed/201': () => {
        hidden = false
        return noContent()
      },
    })
    renderRoute('/app/search')

    await userEvent.click(await screen.findByRole('button', { name: 'Dismiss' }))

    expect(await screen.findByText(/^Hidden lark-parser\/lark\./)).toBeInTheDocument()
    expect(screen.queryByRole('article')).not.toBeInTheDocument()
    expect(screen.getByText(/^You hid the project for “parser”/)).not.toHaveTextContent(
      /Try another keyword|No project found/,
    )
    const tooBig = screen.getByRole('button', { name: 'Too big' })
    await userEvent.click(tooBig)
    await waitFor(() => expect(tooBig).toBeEnabled())
    const [[, init]] = callsTo(fetchMock, 'PATCH', '/api/v1/dismissed/201') as [
      [unknown, RequestInit],
    ]
    expect(JSON.parse(String(init.body))).toEqual({ reason: 'too_big' })

    await userEvent.click(screen.getByRole('button', { name: 'Undo' }))
    expect(await screen.findByRole('article', { name: 'lark-parser/lark' })).toBeInTheDocument()
  })

  it.each([
    ['Save', 'POST /api/v1/saved/201', "Couldn't save."],
    ['Dismiss', 'POST /api/v1/dismissed/201', "Couldn't hide."],
  ])('says next to %s that it failed, and keeps the result', async (name, route, text) => {
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () => json(DONE),
      [route]: () => refused(404, 'not_found', 'Not found.'),
    })
    renderRoute('/app/search')

    await userEvent.click(await screen.findByRole('button', { name }))
    const card = screen.getByRole('article', { name: 'lark-parser/lark' })
    expect(await within(card).findByText(text)).toBeInTheDocument()
    expect(within(card).getByRole('button', { name })).toBeEnabled()
  })

  it.each([
    [{ results: [], hidden_count: 2 }, /^You hid all 2 projects for “parser”/],
    [{ results: [RESULT], hidden_count: 2 }, /2 projects you hid are not shown\./],
    [{ keyword: 'org/tool', outcome: 'match', results: [], hidden_count: 1 }, /because you hid it/],
  ])('says what the user hid: %#', async (extra, text) => {
    mockFetch({ ...ME_ROUTE, [`GET ${URL}`]: () => json(search(job('COMPLETED'), extra)) })
    renderRoute('/app/search')
    expect(await screen.findByText(text)).not.toHaveTextContent(/Try another keyword/)
  })

  it('shows a running search when the user comes back', async () => {
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () => json(search(job('RUNNING', { steps: { search: 'running' } }))),
    })
    renderRoute('/app/search')
    expect(await screen.findByText('Searching GitHub…')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Search' })).toBeDisabled()
  })

  it('suggests another keyword when nothing matches', async () => {
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () =>
        json(search(job('COMPLETED'), { analyzed_count: 20, left_out_count: 20 })),
    })
    renderRoute('/app/search')
    expect(await screen.findByText(/No project found for “parser” matches/)).toHaveTextContent(
      /20 projects found on GitHub were left out .* Try another keyword\./,
    )
  })

  it.each([
    ['match', [RESULT], 'org/tool matches your profile.'],
    ['no_match', [], 'org/tool does not match your public profile.'],
    ['not_found', [], /No public project named org\/tool .* Check the spelling/],
    ['no_license', [], 'ContribFinder does not recommend org/tool because it has no license.'],
    ['dismissed', [], /because you hid it/],
    ['restored', [], /You restored org\/tool\. Search again/],
    ['unchecked', [], 'org/tool could not be checked. Try again later.'],
  ])('says what checking one project found: %s', async (outcome, results, text) => {
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () =>
        json(search(job('COMPLETED'), { keyword: 'org/tool', outcome, results })),
    })
    renderRoute('/app/search')

    expect(await screen.findByText(text)).toBeInTheDocument()
    expect(screen.queryAllByRole('article')).toHaveLength(results.length)
  })

  it.each([[[]], [[RESULT]]])('says when GitHub answered only in part', async (results) => {
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () => json(search(job('COMPLETED'), { incomplete: true, results })),
    })
    renderRoute('/app/search')
    expect(await screen.findByText(/GitHub answered only in part/)).not.toHaveTextContent(
      /Try another keyword/,
    )
  })

  it('says which projects could not be checked', async () => {
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () =>
        json(
          search(job('COMPLETED'), { analyzed_count: 1, unchecked_count: 3, results: [RESULT] }),
        ),
    })
    renderRoute('/app/search')
    expect(await screen.findByText(/3 projects could not be checked/)).not.toHaveTextContent(
      /do not fit/,
    )
  })

  it.each([
    [
      'search_running',
      409,
      'A search is already running.',
      undefined,
      'A search is already running.',
    ],
    ['discovery_running', 409, 'Being refreshed.', undefined, 'Being refreshed.'],
    [
      'search_cooldown',
      429,
      'Later.',
      '240',
      /^You searched recently\. You can search again after /,
    ],
    ['validation_error', 400, 'Invalid input.', undefined, /at most 5 words.*owner\/name/],
  ])('explains %s and keeps the keyword', async (code, status, message, retryAfter, text) => {
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () => json(DONE),
      [`POST ${URL}`]: () => refused(status, code, message, retryAfter),
    })
    renderRoute('/app/search')
    await screen.findByRole('article', { name: 'lark-parser/lark' })

    await userEvent.type(
      screen.getByRole('searchbox', { name: 'Keyword or project' }),
      'compiler{Enter}',
    )

    expect(await screen.findByRole('alert')).toHaveTextContent(text)
    expect(screen.getByRole('searchbox', { name: 'Keyword or project' })).toHaveValue('compiler')
    // The previous search is unchanged.
    expect(screen.getByRole('article', { name: 'lark-parser/lark' })).toBeInTheDocument()
  })

  it.each([
    ['github_auth_invalid', /Sign in with GitHub again to search/],
    ['github_rate_limited', /limiting requests right now\. Please try again later/],
    ['search_refused', /Try another one/],
    ['internal_error', /stopped unexpectedly/],
  ])('explains a search that failed with %s', async (error_code, text) => {
    mockFetch({ ...ME_ROUTE, [`GET ${URL}`]: () => json(search(job('FAILED', { error_code }))) })
    renderRoute('/app/search')
    expect(await screen.findByText(text)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Search' })).toBeEnabled()
    const signIn = screen.queryByRole('link', { name: 'Sign in with GitHub again' })
    if (error_code === 'github_auth_invalid') {
      expect(signIn).toHaveAttribute('href', '/api/v1/auth/github?next=%2Fapp%2Fsearch')
    } else {
      expect(signIn).not.toBeInTheDocument()
    }
  })

  it('offers sign-in when GitHub is not connected', async () => {
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () => json(NEVER),
      [`POST ${URL}`]: () => refused(409, 'github_not_connected', 'Connect your GitHub account.'),
    })
    renderRoute('/app/search')
    await userEvent.type(
      await screen.findByRole('searchbox', { name: 'Keyword or project' }),
      'go{Enter}',
    )
    expect(
      await screen.findByRole('link', { name: 'Sign in with GitHub again' }),
    ).toBeInTheDocument()
  })

  it.each([
    ['RETRYING', 'github_rate_limited', /limiting requests right now\. Trying again at /],
    ['FAILED', 'github_rate_limited', /limiting requests right now\. Please try again after /],
  ])('names the time for a %s search', async (state, error_code, text) => {
    const { retry_at } = minutesAhead(5)
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () => json(search(job(state, { error_code, retry_at }))),
    })
    renderRoute('/app/search')
    expect(await screen.findByText(text)).toBeInTheDocument()
  })

  it('lets the user start over a stalled search', async () => {
    mockFetch({
      ...ME_ROUTE,
      [`GET ${URL}`]: () => json(search(job('RUNNING', { stalled: true }))),
    })
    renderRoute('/app/search')
    expect(await screen.findByText(/^Background work stopped/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Search' })).toBeEnabled()
  })

  it('says when the last search could not be loaded', async () => {
    mockFetch({ ...ME_ROUTE, [`GET ${URL}`]: () => refused(500, 'server_error', 'Broken.') })
    renderRoute('/app/search')
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent('Could not load your last search.'),
    )
  })
})

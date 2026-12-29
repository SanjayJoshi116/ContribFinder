import { QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import { createMemoryRouter, type InitialEntry, RouterProvider } from 'react-router'
import { vi } from 'vitest'

import { createQueryClient } from '@/app/queryClient'
import { readyTime } from '@/features/sync/messages'
import { routes } from '@/routes/routes'

/** Renders the app at `path` (a URL, or a location with navigation state) with the production
 * query client (retry policy, stale time and 401 handling), minus the retry delay. */
export function renderRoute(path: InitialEntry) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  const queryClient = createQueryClient({
    retryDelay: 0,
    navigate: (path) => router.navigate(path, { replace: true }),
    currentPath: () => router.state.location.pathname + router.state.location.search,
  })
  const utils = render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  )
  return { ...utils, router, queryClient }
}

/** Now plus `minutes`, as the API gives it and as the page shows it (with the date after midnight). */
export function minutesAhead(minutes: number) {
  const now = Date.now()
  return {
    retry_at: new Date(now + minutes * 60_000).toISOString(),
    time: readyTime(minutes * 60, now),
  }
}

type Handler = (init: RequestInit | undefined) => Response | Promise<Response>

/** Data versions that never change, so they refetch nothing unless a test says otherwise. */
export const DATA_VERSIONS = {
  github: '2026-09-28T10:00:00Z',
  profile: '2026-09-28T10:01:00Z',
  recommendations: '2026-09-28T10:03:00Z',
}

/** Data versions a test can move forward: spread `route` into `mockFetch`, then `change(...)`
 * the areas a finished job (or a background refresh) touched. Each change gets a new time. */
export function changingVersions() {
  let current = { ...DATA_VERSIONS }
  let changes = 0
  return {
    route: { 'GET /api/v1/sync/versions': () => json(current) } as Record<string, Handler>,
    change(...areas: (keyof typeof DATA_VERSIONS)[]) {
      changes += 1
      const time = new Date(Date.UTC(2026, 9, 27, 12, 0, changes)).toISOString()
      current = { ...current, ...Object.fromEntries(areas.map((area) => [area, time])) }
    },
  }
}

/** Every signed-in page asks for the data versions; tests that care pass their own handler. */
const DEFAULT_HANDLERS: Record<string, Handler> = {
  'GET /api/v1/sync/versions': () => json(DATA_VERSIONS),
}

/** Stubs global fetch with per-"METHOD path" handlers; unmatched requests fail loudly. */
export function mockFetch(handlers: Record<string, Handler>) {
  const all = { ...DEFAULT_HANDLERS, ...handlers }
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString()
    const method = (init?.method ?? 'GET').toUpperCase()
    const handler = all[`${method} ${url}`]
    if (!handler) throw new Error(`Unexpected fetch: ${method} ${url}`)
    return handler(init)
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

export type FetchMock = ReturnType<typeof mockFetch>

/** Requests made so far with `method` to `url` (exact URL, query string included). */
export function callsTo(fetchMock: FetchMock, method: string, url: string) {
  return fetchMock.mock.calls.filter(
    ([input, init]) => String(input) === url && (init?.method ?? 'GET').toUpperCase() === method,
  )
}

export const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })

export const noContent = () => new Response(null, { status: 204 })

export const unauthenticated = () =>
  json({ error: { code: 'not_authenticated', message: 'Not signed in.' } }, 401)

export const ME = {
  id: 1,
  github_username: 'octocat',
  display_name: 'The Octocat',
  avatar_url: 'https://avatars.example/1',
  github_connected: true,
}

export const REPO = {
  id: 11,
  full_name: 'octocat/tools',
  name: 'tools',
  owner_login: 'octocat',
  description: 'Developer tooling',
  html_url: 'https://github.com/octocat/tools',
  default_branch: 'main',
  stars: 5,
  forks: 1,
  open_issues: 0,
  primary_language: 'Python',
  license_spdx: 'MIT',
  is_fork: false,
  is_archived: false,
  github_created_at: '2020-01-01T00:00:00Z',
  github_updated_at: '2026-09-01T00:00:00Z',
  pushed_at: '2026-09-01T00:00:00Z',
  languages: [{ language: 'Python', bytes: 7000 }],
  topics: ['cli'],
  counts_for_profile: true,
}

export const PROFILE = {
  login: 'octocat',
  name: 'The Octocat',
  bio: 'Builds tools',
  avatar_url: 'https://avatars.example/1',
  public_repos: 1,
  github_created_at: '2011-01-25T18:44:36Z',
  has_profile_readme: true,
  synced_at: '2026-09-28T10:00:00Z',
}

export const COMPLETED_JOB = {
  id: 1,
  job_type: 'github_profile_sync',
  status: 'COMPLETED',
  steps: {
    profile: 'done',
    readme: 'done',
    repositories: 'done',
    languages: 'done',
    topics: 'done',
    dependencies: 'done',
    contributions: 'done',
    analysis: 'done',
  },
  attempts: 1,
  error_code: '',
  created_at: '2026-09-28T10:00:00Z',
  started_at: '2026-09-28T10:00:00Z',
  completed_at: '2026-09-28T10:00:05Z',
  retry_at: null,
  stalled: false,
  waiting: false,
  progress: null,
}

/** A last sync that read everything. */
export const COVERAGE = {
  repositories_total: 40,
  repositories_read: 40,
  repositories_unreadable: 0,
  repositories_truncated: false,
  manifests_total: 30,
  manifests_read: 30,
  contributed_total: 2,
  contributed_read: 2,
  contributions_incomplete: false,
  unfinished_steps: [],
}

export const DEVELOPER_PROFILE = {
  summary: 'Works mostly in Python. Frequently uses Django. Interested in developer tooling.',
  languages: [
    { name: 'Python', bytes: 7000, share: 0.7, repo_count: 1 },
    { name: 'TypeScript', bytes: 3000, share: 0.3, repo_count: 1 },
  ],
  preferred_project_size: 'any',
  preferred_issue_difficulty: 'unknown',
  analyzed_at: '2026-09-28T10:00:05Z',
  skill_count: 2,
  interest_count: 1,
  hidden_skills: [],
  hidden_interests: [],
  learning_goals: [],
}

export const SKILLS = [
  {
    id: 1,
    skill: { slug: 'python', name: 'Python', category: 'language' },
    confidence: 0.93,
    evidence_summary: {
      by_source: { readme: 1, language: 8, dependency: 2 },
      repository_count: 8,
      last_observed_at: '2026-09-01T00:00:00Z',
    },
    evidence: [
      {
        source: 'readme',
        repository: null,
        detail: '"Skills" section',
        observed_at: null,
      },
      {
        source: 'language',
        repository: { full_name: 'octocat/tools', html_url: 'https://github.com/octocat/tools' },
        detail: 'Python · 90% of code',
        observed_at: '2026-09-01T00:00:00Z',
      },
    ],
  },
  {
    id: 2,
    skill: { slug: 'django', name: 'Django', category: 'framework' },
    confidence: 0.6,
    evidence_summary: {
      by_source: { dependency: 1 },
      repository_count: 1,
      last_observed_at: '2026-09-01T00:00:00Z',
    },
    evidence: [
      {
        source: 'dependency',
        repository: { full_name: 'octocat/tools', html_url: 'https://github.com/octocat/tools' },
        detail: 'pyproject.toml: django',
        observed_at: '2026-09-01T00:00:00Z',
      },
    ],
  },
]

export const INTERESTS = [
  {
    id: 1,
    interest: { slug: 'developer-tooling', name: 'Developer tooling' },
    strength: 0.5,
    evidence: [
      {
        source: 'topic',
        repository: { full_name: 'octocat/tools', html_url: 'https://github.com/octocat/tools' },
        detail: '"cli"',
        observed_at: '2026-09-01T00:00:00Z',
      },
    ],
  },
]

export const CATALOG = [
  { slug: 'django', name: 'Django', category: 'framework' },
  { slug: 'go', name: 'Go', category: 'language' },
  { slug: 'python', name: 'Python', category: 'language' },
  { slug: 'rust', name: 'Rust', category: 'language' },
]

export const EMPTY_POOL = {
  total: 0,
  eligible: 0,
  awaiting_analysis: 0,
  ineligible: 0,
  by_source: {},
}

export const NEVER_DISCOVERED = { job: null, last_completed_at: null, pool: EMPTY_POOL }

export const NEVER_GENERATED = {
  job: null,
  last_generated_at: null,
  count: 0,
  config_version: null,
}

export function discoveryJob(status: string, error_code = '') {
  const done = status === 'COMPLETED'
  return {
    id: 2,
    job_type: 'repository_discovery',
    status,
    steps: {
      queries: done ? 'done' : 'running',
      search: done ? 'done' : 'pending',
      interactions: done ? 'done' : 'pending',
      analysis: done ? 'done' : 'pending',
      pool: done ? 'done' : 'pending',
    },
    attempts: 1,
    error_code,
    created_at: '2026-09-28T10:00:06Z',
    started_at: '2026-09-28T10:00:06Z',
    completed_at: done || status === 'FAILED' ? '2026-09-28T10:01:00Z' : null,
    retry_at: null,
    stalled: false,
    waiting: false,
    progress: null,
  }
}

/** One page of a paginated list response with `results`; `extra` overrides fields. */
export const page = (results: unknown[], extra: Record<string, unknown> = {}) =>
  json({ count: results.length, next: null, previous: null, results, ...extra })

/** Handlers for a user whose GitHub data has been synced and analyzed. */
export const SYNCED_USER: Record<string, Handler> = {
  'GET /api/v1/sync/status': () =>
    json({ job: COMPLETED_JOB, last_synced_at: COMPLETED_JOB.completed_at }),
  'GET /api/v1/profile/github': () => json(PROFILE),
  'GET /api/v1/profile/repositories?page_size=100': () =>
    json({ count: 1, next: null, previous: null, results: [REPO] }),
  'GET /api/v1/profile/contributions?page_size=100': () => page([]),
  'GET /api/v1/profile': () => json(DEVELOPER_PROFILE),
  'GET /api/v1/profile/skills?page_size=200': () => page(SKILLS),
  'GET /api/v1/profile/interests?page_size=200': () => page(INTERESTS),
  'GET /api/v1/skills': () => json(CATALOG),
  'GET /api/v1/discovery/status': () => json(NEVER_DISCOVERED),
  'GET /api/v1/recommendations/status': () => json(NEVER_GENERATED),
  'GET /api/v1/recommendations': () => page([]),
}

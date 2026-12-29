import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { DeveloperSkill, EvidenceSummary, SkillCategory } from '@/api/types'
import { formatDate } from '@/lib/format'
import {
  COMPLETED_JOB,
  DEVELOPER_PROFILE,
  INTERESTS,
  ME,
  SKILLS,
  SYNCED_USER,
  callsTo,
  json,
  mockFetch,
  page,
  renderRoute,
} from '@/test/render'

import { interestsKey, skillsKey } from './api'
import { CATEGORY_ORDER, evidenceLabel, groupByCategory, lastSeenYear } from './evidence'
import { languageRows, percent } from './languages'

const ME_ROUTE = { 'GET /api/v1/auth/me': () => json(ME) }

beforeEach(() => {
  document.cookie = 'csrftoken=test-csrf-token' // what a save needs
})

afterEach(() => {
  vi.unstubAllGlobals()
})

function summary(bySource: EvidenceSummary['by_source'], repos = 0): EvidenceSummary {
  return { by_source: bySource, repository_count: repos, last_observed_at: null }
}

describe('evidenceLabel', () => {
  it.each([
    [
      summary({ readme: 1, language: 8, dependency: 2 }, 8),
      '8 repositories · dependencies · README',
    ],
    [summary({ readme: 1 }), 'README'],
    [summary({ topic: 1 }, 1), '1 repository · topics'],
    [
      summary({ pull_request: 2, repeated_contribution: 1, commit: 1 }, 2),
      '2 repositories · repeated contributions · pull requests · pushes',
    ],
    [summary({ contributed_topic: 1 }, 1), '1 repository · topics of other projects'],
    // Language evidence whose repository is gone still names its kind; never an empty label.
    [summary({ language: 2 }, 0), 'repository languages'],
    [summary({}), 'evidence recorded'],
  ])('%o → %s', (input, expected) => {
    expect(evidenceLabel(input)).toBe(expected)
  })
})

describe('lastSeenYear', () => {
  const now = Date.parse('2026-12-15T12:00:00Z')
  const seen = (source: 'readme' | 'language', observed_at: string | null) => ({
    source,
    repository: null,
    detail: '',
    observed_at,
  })

  it('names the year of the newest evidence when it is over a year old', () => {
    const evidence = [
      seen('language', '2021-06-01T12:00:00Z'),
      seen('language', '2023-03-10T12:00:00Z'),
      seen('readme', '2026-12-14T12:00:00Z'),
    ]
    expect(lastSeenYear(evidence, now)).toBe(2023)
  })

  it('says nothing about a current skill or one known only from the README', () => {
    expect(lastSeenYear([seen('language', '2026-10-15T12:00:00Z')], now)).toBeNull()
    expect(lastSeenYear([seen('readme', '2020-01-01T12:00:00Z')], now)).toBeNull()
    expect(lastSeenYear([seen('language', null)], now)).toBeNull()
  })
})

describe('CATEGORY_ORDER', () => {
  it('lists every category of the API, so no skill is left without a group', () => {
    // Every value of the generated CategoryEnum (src/api/schema.d.ts).
    const all: SkillCategory[] = [
      'language',
      'framework',
      'library',
      'database',
      'cloud',
      'devops',
      'tool',
    ]
    expect([...CATEGORY_ORDER].sort()).toEqual([...all].sort())
  })
})

describe('groupByCategory', () => {
  it('orders categories and drops empty ones', () => {
    const groups = groupByCategory(SKILLS as DeveloperSkill[])
    expect(groups.map(([category, skills]) => [category, skills.map((s) => s.skill.name)])).toEqual(
      [
        ['language', ['Python']],
        ['framework', ['Django']],
      ],
    )
  })
})

/** Languages with these byte counts; `share` is rounded as the API does. */
function languages(bytes: number[]) {
  const total = bytes.reduce((sum, b) => sum + b, 0)
  return bytes.map((b, i) => ({
    name: `L${i}`,
    bytes: b,
    share: Math.round((b / total) * 100) / 100,
    repo_count: 1,
  }))
}

describe('languageRows', () => {
  it('keeps the top 8 and folds the rest into Other', () => {
    const rows = languageRows(languages([10, 10, 10, 10, 10, 10, 10, 10, 10, 10]))
    expect(rows).toHaveLength(9)
    expect(rows.at(-1)).toEqual({ name: 'Other', share: 0.2 })
  })

  it('shows 9 languages by name, without Other', () => {
    const rows = languageRows(languages([10, 10, 10, 10, 10, 10, 10, 10, 10]))
    expect(rows).toHaveLength(9)
    expect(rows.map((row) => row.name)).not.toContain('Other')
  })

  it('orders rows by bytes whatever order the API gives', () => {
    const rows = languageRows(languages([1, 5, 3]))
    expect(rows.map((row) => row.name)).toEqual(['L1', 'L2', 'L0'])
  })

  it('counts many small languages in Other from bytes', () => {
    // 8 large languages, then 12 at 0.3% each: the API rounds each of those shares to 0.
    const rows = languageRows(languages([...Array(8).fill(1203), ...Array(12).fill(30)]))
    const other = rows.at(-1)!
    expect(other.name).toBe('Other')
    expect(percent(other.share)).toBe('4%')
    expect(rows.reduce((sum, row) => sum + row.share, 0)).toBeCloseTo(1)
  })
})

describe('percent', () => {
  it.each([
    [0.002, '<1%'],
    [0.005, '1%'],
    [0.73, '73%'],
    [0, '0%'],
  ])('%f → %s', (share, expected) => {
    expect(percent(share)).toBe(expected)
  })
})

describe('profile page', () => {
  it('shows summary, skills grouped by category, interests and languages', async () => {
    mockFetch({ ...ME_ROUTE, ...SYNCED_USER })
    renderRoute('/app')

    expect(await screen.findByText(/works mostly in python/i)).toBeInTheDocument()

    const skills = await screen.findByRole('region', { name: 'Skills' })
    const languages = await within(skills).findByRole('list', { name: 'Language skills' })
    expect(within(languages).getByText('Python')).toBeInTheDocument()
    expect(
      within(languages).getByText('8 repositories · dependencies · README'),
    ).toBeInTheDocument()
    expect(within(skills).getByRole('list', { name: 'Framework skills' })).toHaveTextContent(
      'Django',
    )
    // Confidence is never printed as a number (evidence details, such as "90% of code", are
    // inside the collapsed disclosures, not on the bars).
    for (const bar of within(skills).getAllByRole('listitem')) {
      const summary = bar.querySelector('summary')
      if (summary) expect(summary.textContent).not.toMatch(/\d+\s*%|0\.93/)
    }

    const interests = screen.getByRole('list', { name: 'Interests' })
    expect(within(interests).getByText('Developer tooling')).toBeInTheDocument()

    // Distinct names: no within() needed to tell the skill list from the chart.
    expect(await screen.findByRole('list', { name: 'Languages by code' })).toHaveTextContent(
      'Python 70%',
    )
    expect(screen.getByRole('list', { name: 'Language skills' })).toBeInTheDocument()

    // Experience level is never shown.
    expect(document.body.textContent).not.toMatch(/beginner|intermediate|experienced/i)
  })

  it('expands a skill to show its evidence with repository links', async () => {
    mockFetch({ ...ME_ROUTE, ...SYNCED_USER })
    renderRoute('/app')

    const name = await screen.findByTitle('Django')
    const details = name.closest('details')!
    expect(details).not.toHaveAttribute('open')
    expect(details.querySelector('[aria-controls]')).toBeNull()
    await userEvent.click(name)
    expect(details).toHaveAttribute('open')

    const evidence = screen.getByRole('list', { name: 'Evidence for Django' })
    expect(within(evidence).getByText('Dependency')).toBeInTheDocument()
    expect(within(evidence).getByRole('link', { name: 'octocat/tools' })).toHaveAttribute(
      'href',
      'https://github.com/octocat/tools',
    )
  })

  it('links a framework to the recommendations that use it, and a database to none', async () => {
    const scrollIntoView = vi.fn()
    Element.prototype.scrollIntoView = scrollIntoView
    try {
      mockFetch({
        ...ME_ROUTE,
        ...SYNCED_USER,
        'GET /api/v1/profile/skills?page_size=200': () =>
          page([
            ...SKILLS,
            {
              ...SKILLS[1]!,
              id: 3,
              skill: { slug: 'postgresql', name: 'PostgreSQL', category: 'database' },
            },
          ]),
        'GET /api/v1/recommendations?size=small&page=2': () => page([]),
        'GET /api/v1/recommendations?framework=django': () => page([]),
      })
      const { router } = renderRoute('/app?size=small&page=2')

      const database = await screen.findByTitle('PostgreSQL')
      await userEvent.click(database)
      await screen.findByRole('list', { name: 'Evidence for PostgreSQL' })
      expect(within(database.closest('details')!).queryByText(/Recommended projects/)).toBeNull()

      await userEvent.click(screen.getByTitle('Django'))
      await userEvent.click(
        await screen.findByRole('link', { name: 'Recommended projects with Django' }),
      )
      expect(router.state.location.search).toBe('?framework=django')
      expect(await screen.findByRole('combobox', { name: 'Framework' })).toHaveValue('django')
      expect(screen.getByRole('heading', { name: 'Recommended projects' })).toHaveFocus()
    } finally {
      delete (Element.prototype as Partial<Element>).scrollIntoView
    }
  })

  it('shows when each interest signal was observed', async () => {
    mockFetch({ ...ME_ROUTE, ...SYNCED_USER })
    renderRoute('/app')

    const interests = await screen.findByRole('list', { name: 'Interests' })
    await userEvent.click(within(interests).getByText('Developer tooling'))
    const evidence = screen.getByRole('list', { name: 'Evidence for Developer tooling' })
    expect(evidence).toHaveTextContent('Repository topic')
    expect(evidence).toHaveTextContent(formatDate('2026-09-01T00:00:00Z'))
  })

  it('keeps an expanded skill and interest open when a re-analysis recreates their rows', async () => {
    let reanalyzed = false
    const renumbered = <T extends { id: number }>(rows: T[]) =>
      rows.map((row) => ({ ...row, id: row.id + 100 }))
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/profile/skills?page_size=200': () =>
        page(reanalyzed ? renumbered(SKILLS) : SKILLS),
      'GET /api/v1/profile/interests?page_size=200': () =>
        page(reanalyzed ? renumbered(INTERESTS) : INTERESTS),
    })
    const { queryClient } = renderRoute('/app')
    const skill = (await screen.findByTitle('Django')).closest('details')!
    await userEvent.click(screen.getByTitle('Django'))
    const tooling = () =>
      within(screen.getByRole('list', { name: 'Interests' })).getByText('Developer tooling')
    await userEvent.click(tooling())
    const interest = tooling().closest('details')!

    reanalyzed = true
    await act(async () => {
      await queryClient.refetchQueries({ queryKey: skillsKey })
      await queryClient.refetchQueries({ queryKey: interestsKey })
    })

    await waitFor(() => expect(screen.getByTitle('Django').closest('details')).toBe(skill))
    expect(skill).toHaveAttribute('open')
    expect(tooling().closest('details')).toBe(interest)
    expect(interest).toHaveAttribute('open')
  })

  it('shows a preparing state when the profile is not analyzed yet', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/profile': () =>
        json({ error: { code: 'not_analyzed', message: 'Not built yet.' } }, 404),
    })
    renderRoute('/app')

    expect(await screen.findByText(/being prepared/i)).toBeInTheDocument()
    expect(screen.getByRole('list', { name: 'Repositories' })).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Skills' })).not.toBeInTheDocument()
  })
})

describe('hiding skills and interests', () => {
  const PATH = '/api/v1/profile/hidden'
  const FLASK = {
    ...SKILLS[1]!,
    id: 3,
    skill: { slug: 'flask', name: 'Flask', category: 'framework' },
  }
  const TWO_FRAMEWORKS = {
    'GET /api/v1/profile/skills?page_size=200': () => page([...SKILLS, FLASK]),
  }
  const bodies = (fetchMock: ReturnType<typeof mockFetch>) =>
    callsTo(fetchMock, 'PUT', PATH).map(([, init]) => JSON.parse(String(init!.body)))

  it('hides a skill at once, keeps the focus near and shows it again', async () => {
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      ...TWO_FRAMEWORKS,
      [`PUT ${PATH}`]: (init) => json(JSON.parse(String(init!.body))),
    })
    renderRoute('/app')
    await userEvent.click(await screen.findByTitle('Django'))
    expect(screen.queryByText('Hidden skills')).not.toBeInTheDocument()
    await userEvent.click(
      await screen.findByRole('button', { name: 'Hide Django from your profile' }),
    )

    const hidden = await screen.findByRole('list', { name: 'Hidden skills' })
    expect(hidden).toHaveTextContent('Django')
    expect(screen.queryByTitle('Django')).not.toBeInTheDocument()
    expect(screen.getByTitle('Flask').closest('summary')).toHaveFocus()

    const again = within(hidden).getByRole('button', { name: 'Show Django again' })
    await waitFor(() => expect(again).toBeEnabled())
    await userEvent.click(again)
    expect(await screen.findByTitle('Django')).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Hidden skills' })).not.toBeInTheDocument()
    expect(screen.getByRole('group', { name: 'Skills' })).toHaveFocus()
    await waitFor(() =>
      expect(bodies(fetchMock)).toEqual([
        { skills: ['django'], interests: [] },
        { skills: [], interests: [] },
      ]),
    )
  })

  it('sends the complete set and lists what is hidden already', async () => {
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      'GET /api/v1/profile': () =>
        json({ ...DEVELOPER_PROFILE, hidden_skills: [{ slug: 'angular', name: 'Angular' }] }),
      [`PUT ${PATH}`]: (init) => json(JSON.parse(String(init!.body))),
    })
    renderRoute('/app')
    expect(await screen.findByRole('list', { name: 'Hidden skills' })).toHaveTextContent('Angular')
    const interests = await screen.findByRole('list', { name: 'Interests' })
    await userEvent.click(within(interests).getByText('Developer tooling'))
    await userEvent.click(
      screen.getByRole('button', { name: 'Hide Developer tooling from your profile' }),
    )
    expect(await screen.findByText('No other interests detected.')).toBeInTheDocument()
    expect(bodies(fetchMock)).toEqual([{ skills: ['angular'], interests: ['developer-tooling'] }])
  })

  it('brings the interest back with an error text when hiding fails', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      [`PUT ${PATH}`]: () => json({ error: { code: 'error', message: 'No.' } }, 500),
    })
    renderRoute('/app')
    const interests = await screen.findByRole('list', { name: 'Interests' })
    await userEvent.click(within(interests).getByText('Developer tooling'))
    await userEvent.click(
      screen.getByRole('button', { name: 'Hide Developer tooling from your profile' }),
    )
    expect(await screen.findByText("Couldn't hide Developer tooling.")).toBeInTheDocument()
    expect(screen.getByRole('list', { name: 'Interests' })).toHaveTextContent('Developer tooling')
    expect(screen.queryByRole('list', { name: 'Hidden interests' })).not.toBeInTheDocument()
  })
})

describe('learning goals', () => {
  const PATH = '/api/v1/profile/goals'
  const goals = async () => {
    await screen.findByRole('combobox', { name: 'Technology' })
    return within(screen.getByRole('region', { name: 'Want to learn' }))
  }
  const add = async (section: Awaited<ReturnType<typeof goals>>, name: string) => {
    await userEvent.selectOptions(section.getByRole('combobox'), name)
    await userEvent.click(section.getByRole('button', { name: 'Add' }))
  }

  it('adds and saves a goal and says what happens next', async () => {
    const fetchMock = mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      [`PUT ${PATH}`]: () => json({ skills: ['rust'] }),
    })
    renderRoute('/app')
    const section = await goals()
    expect(section.queryByRole('button', { name: 'Save' })).not.toBeInTheDocument()
    await add(section, 'Rust')
    expect(section.getByRole('combobox')).toHaveFocus()
    expect(section.queryByRole('option', { name: 'Rust' })).not.toBeInTheDocument()
    await userEvent.click(section.getByRole('button', { name: 'Save' }))

    expect(await section.findByText(/looking for new projects/i)).toBeInTheDocument()
    expect(section.getByRole('list')).toHaveTextContent('Rust')
    expect(section.getByRole('heading', { name: 'Want to learn' })).toHaveFocus()
    const [put] = callsTo(fetchMock, 'PUT', PATH)
    expect(JSON.parse(String(put![1]!.body))).toEqual({ skills: ['rust'] })
  })

  it('stops at three goals and says why', async () => {
    mockFetch({ ...ME_ROUTE, ...SYNCED_USER })
    renderRoute('/app')
    const section = await goals()
    for (const name of ['Rust', 'Go', 'Django']) await add(section, name)
    expect(section.queryByRole('combobox')).not.toBeInTheDocument()
    expect(section.getByText(/up to 3 technologies/i)).toBeInTheDocument()
    await userEvent.click(section.getByRole('button', { name: 'Remove Go' }))
    expect(section.getByRole('combobox')).toHaveFocus()
  })

  it('keeps the draft when saving fails', async () => {
    mockFetch({
      ...ME_ROUTE,
      ...SYNCED_USER,
      [`PUT ${PATH}`]: () => json({ error: { code: 'error', message: 'No.' } }, 500),
    })
    renderRoute('/app')
    const section = await goals()
    await add(section, 'Rust')
    await userEvent.click(section.getByRole('button', { name: 'Save' }))
    expect(await section.findByText(/could not save/i)).toBeInTheDocument()
    expect(section.getByRole('list')).toHaveTextContent('Rust')
    expect(section.getByRole('button', { name: 'Save' })).toBeEnabled()
  })
})

describe('onboarding analysis failure', () => {
  it('explains that the profile could not be built and offers a retry', async () => {
    mockFetch({
      ...ME_ROUTE,
      'GET /api/v1/sync/status': () =>
        json({
          job: {
            ...COMPLETED_JOB,
            status: 'FAILED',
            error_code: 'analysis_failed',
            steps: { ...COMPLETED_JOB.steps, analysis: 'failed' },
          },
          last_synced_at: null,
        }),
    })
    renderRoute('/onboarding')

    expect(await screen.findByRole('alert')).toHaveTextContent(/profile could not be built/i)
    expect(screen.getByRole('button', { name: /try again/i })).toBeInTheDocument()
  })
})

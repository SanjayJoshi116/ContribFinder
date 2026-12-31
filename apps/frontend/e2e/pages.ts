import type { Locator, Page } from '@playwright/test'

import type { SeededUser } from './fixtures.ts'

export interface CheckedPage {
  name: string
  /** As in `src/routes/routes.tsx`; `e2e-pages.test.ts` fails for a route missing here. */
  route: string
  user?: SeededUser
  /** The address to open: the route itself when left out. */
  start?: string
  /** For a page whose address holds an id: the link to it on the start page. */
  link?: (page: Page) => Locator
  /** A text that proves the page is in the state it is listed for. */
  shows?: RegExp
}

const firstProject = (page: Page) =>
  page.getByRole('article').first().getByRole('heading').getByRole('link')
const firstIssue = (page: Page) => page.locator('main a[href*="/app/issues/"]').first()

/** Every page of the app, opened by `pages.spec.ts`. Their users are only read. */
export const PAGES: readonly CheckedPage[] = [
  { name: 'sign-in', route: '/' },
  { name: 'privacy', route: '/privacy' },
  { name: 'sample', route: '/sample' },
  { name: 'unknown address', route: '*', start: '/no-such-page' },
  { name: 'onboarding', route: '/onboarding', user: 'e2e-unsynced' },
  { name: 'dashboard', route: '/app', user: 'e2e-dashboard' },
  {
    name: 'project',
    route: '/app/recommendations/:id',
    user: 'e2e-dashboard',
    start: '/app',
    link: firstProject,
  },
  { name: 'issues', route: '/app/issues', user: 'e2e-dashboard' },
  {
    name: 'issue',
    route: '/app/issues/:id',
    user: 'e2e-dashboard',
    start: '/app/issues',
    link: firstIssue,
  },
  { name: 'saved projects', route: '/app/saved', user: 'e2e-dashboard' },
  { name: 'search', route: '/app/search', user: 'e2e-dashboard' },
  { name: 'account', route: '/app/account', user: 'e2e-dashboard' },

  // Difficult projects (`e2e_seed._seed_awkward_pool`).
  { name: 'dashboard, awkward projects', route: '/app', user: 'e2e-awkward' },
  {
    name: 'project, longest name',
    route: '/app/recommendations/:id',
    user: 'e2e-awkward',
    start: '/app',
    link: (page) => page.getByRole('link', { name: 'n'.repeat(100) }).first(),
  },
  { name: 'issues, awkward projects', route: '/app/issues', user: 'e2e-awkward' },
  {
    name: 'issue, longest name',
    route: '/app/issues/:id',
    user: 'e2e-awkward',
    start: '/app/issues',
    link: (page) => page.getByRole('link', { name: /x{200}/ }).first(),
  },
  {
    name: 'saved and hidden, awkward projects',
    route: '/app/saved',
    user: 'e2e-awkward',
    shows: /renamed-org\/old-name/,
  },

  // Difficult states.
  {
    name: 'onboarding, first sync failed',
    route: '/onboarding',
    user: 'e2e-sync-failed',
    shows: /GitHub is not responding right now/,
  },
  {
    name: 'dashboard, refresh waits',
    route: '/app',
    user: 'e2e-waiting',
    shows: /GitHub is limiting requests right now\. Trying again at/,
  },
  {
    name: 'dashboard, nothing found',
    route: '/app',
    user: 'e2e-nothing-found',
    shows: /No suitable projects yet/,
  },
]

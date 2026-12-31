import type { Page } from '@playwright/test'

import { expect, test, type SeededUser } from './fixtures.ts'

type SignIn = (user: SeededUser) => Promise<void>

/** Tests that change data sign in as their own user; the rest read `e2e-dashboard`. */
async function dashboard(page: Page, signInAs: SignIn, user: SeededUser = 'e2e-dashboard') {
  await signInAs(user)
  await page.goto('/app')
}

test('shows the profile and labeled recommendations, never a percentage', async ({
  page,
  signInAs,
}) => {
  await dashboard(page, signInAs)
  await expect(page.getByRole('heading', { name: 'Skills' })).toBeVisible()
  await expect(page.getByRole('region', { name: 'Skills' })).toContainText('Python')
  const cards = page.getByRole('article')
  await expect(cards).toHaveCount(20)
  const first = page.getByRole('article', { name: 'project-01' })
  await expect(first).toContainText(/(Strong|Good|Partial) match/)
  await expect(page.getByRole('region', { name: 'Recommended projects' })).not.toContainText('%')
  await expect(page.getByRole('navigation', { name: 'Recommendation pages' })).toBeVisible()
})

test('saves a project and lists it on the saved page', async ({ page, signInAs }) => {
  await dashboard(page, signInAs, 'e2e-save')
  const card = page.getByRole('article', { name: 'project-03' })
  await card.getByRole('button', { name: 'Save' }).click()
  await expect(card.getByRole('button', { name: 'Saved' })).toBeEnabled()

  await page.getByRole('link', { name: 'Saved and hidden projects' }).click()
  await expect(page.getByRole('article', { name: 'seed-org/project-03' })).toBeVisible()
})

test('dismisses a project and brings it back with Undo', async ({ page, signInAs }) => {
  await dashboard(page, signInAs, 'e2e-dismiss')
  const card = page.getByRole('article', { name: 'project-07' })
  await card.getByRole('button', { name: 'Dismiss', exact: true }).click()
  await expect(card).toBeHidden()
  const notice = page.getByRole('status').filter({ hasText: 'Hidden seed-org/project-07' })

  await notice.getByRole('button', { name: 'Undo' }).click()

  // Restore regenerates (inline in these tests), which brings the project back.
  await expect(page.getByRole('article', { name: 'project-07' })).toBeVisible()
  await page.goto('/app/saved')
  await expect(page.getByText('No hidden projects.')).toBeVisible()
})

test('saves one search result, hides another and undoes it', async ({ page, signInAs }) => {
  await signInAs('e2e-search')
  await page.goto('/app/search')
  const kept = page.getByRole('article', { name: 'found-org/tool-1' })
  await kept.getByRole('button', { name: 'Save' }).click()
  await expect(kept.getByRole('button', { name: 'Saved' })).toBeEnabled()

  const other = page.getByRole('article', { name: 'found-org/tool-2' })
  await other.getByRole('button', { name: 'Dismiss', exact: true }).click()
  await expect(other).toBeHidden()
  await page.getByRole('button', { name: 'Undo' }).click()
  await expect(other).toBeVisible()

  await page.goto('/app/saved')
  await expect(page.getByRole('article', { name: 'found-org/tool-1' })).toContainText(
    'Matches your profile, but is not in your current recommendations.',
  )
})

test('filters the list of issues, opens one and comes back', async ({ page, signInAs }) => {
  await dashboard(page, signInAs)
  await page.getByRole('link', { name: 'Issues', exact: true }).click()
  await page.getByRole('combobox', { name: 'Contribution type' }).selectOption('bug_fix')
  await expect(page).toHaveURL(/contribution_type=bug_fix/)
  await page
    .getByRole('link', { name: /Fix the Django settings loader/ })
    .first()
    .click()
  await expect(page.getByRole('region', { name: 'From GitHub' })).toBeVisible()

  await page.getByRole('link', { name: '← Back to issues' }).click()
  await expect(page.getByRole('combobox', { name: 'Contribution type' })).toHaveValue('bug_fix')
})

test('the relevant-issues link lands on the issues', async ({ page, signInAs }) => {
  await dashboard(page, signInAs)
  const card = page.getByRole('article', { name: 'project-01' })
  await card.getByRole('link', { name: /open issues?/ }).click()

  const heading = page.getByRole('heading', { name: 'Relevant issues' })
  await expect(heading).toBeFocused()
  await expect(heading).toBeInViewport()
})

test('the way back from a detail page returns to the list page it was opened from', async ({
  page,
  signInAs,
}) => {
  await dashboard(page, signInAs)
  await page.getByRole('button', { name: 'Next' }).click()
  await expect(page).toHaveURL(/\/app\?page=2$/)
  const card = page.getByRole('article').first()
  await card.getByRole('heading').getByRole('link').click()
  await expect(page).toHaveURL(/\/app\/recommendations\/\d+$/)

  await page.getByRole('link', { name: '← Back to recommendations' }).click()

  await expect(page).toHaveURL(/\/app\?page=2$/)
  await expect(page.getByText('Page 2')).toBeVisible()
})

test('a missing recommendation is a dead end with a focused heading', async ({
  page,
  signInAs,
  pageProblems,
}) => {
  await signInAs('e2e-dashboard')
  await page.goto('/app/recommendations/999999999')
  const heading = page.getByRole('heading', { level: 1, name: /no longer exists/ })
  await expect(heading).toBeFocused()
  expect(pageProblems.take()).toEqual([expect.stringMatching(/^404 GET .*\/999999999$/)])
  await page.getByRole('link', { name: 'Back to your dashboard' }).click()
  await expect(page.getByRole('heading', { name: 'Skills' })).toBeVisible()
})

test('leaves a repository out of the profile and marks it', async ({ page, signInAs }) => {
  await dashboard(page, signInAs, 'e2e-choose')
  await page.getByRole('button', { name: 'Choose repositories' }).click()
  await page.getByRole('checkbox', { name: /own-1 for my profile/ }).uncheck()
  await page.getByRole('button', { name: 'Save', exact: true }).last().click()

  const marked = page
    .getByRole('list', { name: 'Repositories' })
    .getByRole('listitem')
    .filter({ hasText: 'left out of your profile' })
  await expect(page.getByRole('button', { name: 'Choose repositories' })).toBeFocused()
  await expect(marked).toHaveCount(1)
  await page.reload()
  await expect(marked).toContainText('own-1')
})

import { expect, test } from './fixtures.ts'
import { standInRequests } from './stand-in.ts'

test('a first sign-in ends at a recommended project with an issue', async ({ page }) => {
  test.setTimeout(60_000) // the sign-in alone may take 25 s
  await page.goto('/')
  await page.getByRole('link', { name: 'Continue with GitHub' }).click()

  // Without a worker, sync, analysis, discovery and generation all run before the redirect.
  await expect(page.getByRole('heading', { name: /^Welcome, Newcomer/ })).toBeVisible({
    timeout: 25_000,
  })
  // Before the results: an address the stand-in does not know is the likely cause of missing ones.
  const { unknown } = await standInRequests(page)
  expect(unknown, 'answer these in scripts/e2e-github.mjs').toEqual([])
  await expect(page.getByRole('region', { name: 'Skills' })).toContainText('Django')

  const card = page.getByRole('article', { name: 'web-tools' })
  await expect(card.getByRole('list', { name: 'Why it matches' })).toBeVisible()
  await card.getByRole('heading').getByRole('link').click()
  await expect(page.getByRole('link', { name: /Fix the Django settings loader/ })).toBeVisible()
})

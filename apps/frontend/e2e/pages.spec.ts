import type { Page } from '@playwright/test'
import axe from 'axe-core'

import { expect, test } from './fixtures.ts'
import { PAGES } from './pages.ts'

// Strings, not functions, in `evaluate`: e2e code is typed without the DOM library.
const EXTRA_WIDTH = 'document.documentElement.scrollWidth - document.documentElement.clientWidth'
// Colors change over a moment; measured in between, their contrast would be a wrong one.
// Asked by state: `finished` may never resolve for one inside a closed, hidden section.
const RUNNING_TRANSITIONS = `document.getAnimations()
  .filter((animation) => animation instanceof CSSTransition && animation.playState === 'running')
  .length`
const FINDINGS = `axe.run(document, { resultTypes: ['violations'] }).then(({ violations }) =>
  violations.flatMap(({ id, nodes }) =>
    nodes.map((node) => id + ' ' + node.target.join(' ') + ': ' + node.failureSummary)))`

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

// Each page is opened once and then resized and recolored, so the shared user stays far below
// the request limit.
for (const { name, route, user, start = route, link, shows } of PAGES) {
  test(`${name}: fits, readable, one main heading`, async ({ page, signInAs }) => {
    if (user) await signInAs(user)
    await open(page, start)
    if (link) await open(page, (await link(page).getAttribute('href'))!)
    if (shows) await expect(page.getByText(shows).first()).toBeVisible()
    await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1)
    await page.evaluate(axe.source)

    for (const colorScheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme })
      for (const width of [1280, 375]) {
        await page.setViewportSize({ width, height: 800 })
        await expect.poll(() => page.evaluate(RUNNING_TRANSITIONS)).toBe(0)
        const where = `${width} px, ${colorScheme}`
        expect.soft(await page.evaluate(EXTRA_WIDTH), `too wide at ${where}`).toBe(0)
        expect.soft(await page.evaluate(FINDINGS), `accessibility at ${where}`).toEqual([])
      }
    }
  })
}

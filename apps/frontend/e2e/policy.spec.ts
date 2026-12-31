import { CONTENT_SECURITY_POLICY } from '../csp.config.ts'
import { expect, test } from './fixtures.ts'

const IMG_SRC = CONTENT_SECURITY_POLICY.split('; ').find((d) => d.startsWith('img-src '))!

// Canaries for the `pageProblems` fixture: if Chromium's wording or an event changes, these fail
// instead of every check going silent.
test('a blocked foreign image is recorded as a policy violation', async ({
  page,
  pageProblems,
}) => {
  test.skip(process.env.E2E_DEV_SERVER === '1', 'the dev server sends no policy')
  await page.goto('/')
  // A string, not a function: e2e code is typed without the DOM library.
  await page.evaluate(`{
    const image = document.createElement('img')
    image.src = 'https://example.com/csp-canary.png'
    document.body.append(image)
  }`)

  await expect.poll(() => pageProblems.seen.length).toBeGreaterThan(0)
  // Each blocked load is one entry; a duplicate entry must not fail the canary (E2EC-7).
  for (const violation of pageProblems.take()) expect(violation).toContain(`"${IMG_SRC}"`)
})

test('an uncaught error is recorded as a problem', async ({ page, pageProblems }) => {
  await page.goto('/')
  await page.evaluate(`setTimeout(() => { throw new Error('canary error') })`)

  await expect.poll(() => pageProblems.seen.length).toBeGreaterThan(0)
  expect(pageProblems.take()).toEqual([expect.stringContaining('canary error')])
})

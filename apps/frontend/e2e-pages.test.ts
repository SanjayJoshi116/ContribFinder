import { readFileSync } from 'node:fs'
import path from 'node:path'

import { expect, it } from 'vitest'

import { PAGES } from './e2e/pages.ts'

// Read as text: the routes import the whole app, which this project's TypeScript settings
// (Node, no JSX) cannot check.
it('lists every route for the browser checks', () => {
  const file = path.join(import.meta.dirname, 'src/routes/routes.tsx')
  const routes = [...readFileSync(file, 'utf-8').matchAll(/\bpath: '([^']+)'/g)].map(([, p]) => p)

  expect(routes).toContain('/app')
  expect(new Set(PAGES.map((page) => page.route))).toEqual(new Set(routes))
})

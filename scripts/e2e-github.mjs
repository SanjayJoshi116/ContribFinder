// Stand-in for GitHub in the browser tests (started by Playwright, `config.settings.e2e` points
// to it): sign-in and the fixed public data of one invented developer and three projects. Only
// what the app asks for; anything else gets 501 and is listed under `/_requests`, so a new
// request of the app fails `e2e/first-visit.spec.ts` instead of reading as "not there".
import { createHash, randomUUID } from 'node:crypto'
import { createServer } from 'node:http'

import { recordProcess } from './child.mjs'
import { isMain } from './env.mjs'

// As in config/settings/e2e.py.
export const APP = {
  id: 'e2e-client-id',
  secret: 'e2e-client-secret',
  callback: 'http://localhost:5174/api/v1/auth/github/callback',
}
const MANIFEST = '[project]\nname = "sample"\ndependencies = ["django>=5"]\n'
const PROJECTS = ['web-tools', 'admin-kit', 'form-helper']

const daysAgo = (days) => new Date(Date.now() - days * 86_400_000).toISOString()

function repository(id, owner, name, extra = {}) {
  const fullName = `${owner}/${name}`
  return {
    id,
    name,
    full_name: fullName,
    owner: { login: owner },
    private: false,
    html_url: `https://github.com/${fullName}`,
    description: `The project ${name} of the browser tests.`,
    default_branch: 'main',
    language: 'Python',
    license: { spdx_id: 'MIT' },
    topics: ['django', 'developer-tools'],
    stargazers_count: 800,
    forks_count: 20,
    open_issues_count: 1,
    created_at: daysAgo(900),
    updated_at: daysAgo(1),
    pushed_at: daysAgo(1),
    ...extra,
  }
}

const projects = () => PROJECTS.map((name, n) => repository(710_001 + n, 'stand-in-org', name))
const owned = ({ number, login }) => [
  repository(720_000 + number, login, 'shop', { stargazers_count: 0 }),
]

const issue = () => ({
  id: 7_100_010,
  number: 1,
  title: 'Fix the Django settings loader',
  body: 'The loader ignores an empty value. Python and Django only.',
  labels: [{ name: 'good first issue' }, { name: 'bug' }],
  state: 'open',
  locked: false,
  assignees: [],
  comments: 0,
  author_association: 'NONE',
  html_url: 'https://github.com/stand-in-org/web-tools/issues/1',
  created_at: daysAgo(10),
  updated_at: daysAgo(1),
})

const NOT_FOUND = { status: 404, body: { message: 'Not Found' } }
const ok = (body) => ({ status: 200, body })

/** What is known about one repository, by the rest of its address; undefined for the unknown. */
function aboutRepository(repo, rest) {
  switch (rest) {
    case '':
      return ok(repo)
    case '/languages':
      return ok({ Python: 9000 })
    case '/contents/':
      return ok([{ name: 'pyproject.toml', type: 'file', size: MANIFEST.length }])
    case '/contents/pyproject.toml':
      return ok(MANIFEST)
    case '/git/trees/HEAD':
      return ok({
        truncated: false,
        tree: [{ path: 'pyproject.toml', type: 'blob', mode: '100644', size: MANIFEST.length }],
      })
    case '/community/profile':
      return ok({
        files: { contributing: { html_url: `${repo.html_url}/blob/main/CONTRIBUTING.md` } },
      })
    case '/labels':
      return ok([{ name: 'good first issue' }, { name: 'bug' }])
    case '/issues':
      return ok(repo.name === PROJECTS[0] ? [issue()] : [])
    case '/commits':
    case '/contributors':
      return ok([{}])
    case '/issues/comments':
    case '/pulls':
      return ok([])
    case '/readme':
    case '/releases/latest':
    case '/contents/.github/ISSUE_TEMPLATE':
    case '/contents/.github/workflows':
      return NOT_FOUND
  }
}

/** The server, not listening yet. Every sign-in is a new developer (`newcomer-1`, ...). */
export function standIn() {
  let developers = 0
  const codes = new Map() // code -> { developer, challenge }
  const tokens = new Map() // access token -> developer
  const revoked = [] // "grant" or "token", one per request
  const unknown = []

  function authorize(query) {
    const right =
      query.get('client_id') === APP.id &&
      query.get('redirect_uri') === APP.callback &&
      query.get('state') &&
      query.get('code_challenge') &&
      query.get('code_challenge_method') === 'S256'
    if (!right) return { status: 400, body: { message: 'Wrong sign-in request' } }
    const number = ++developers
    const code = randomUUID()
    codes.set(code, {
      developer: { number, login: `newcomer-${number}` },
      challenge: query.get('code_challenge'),
    })
    const target = new URL(APP.callback)
    target.search = new URLSearchParams({ code, state: query.get('state') }).toString()
    return { status: 302, location: target.href }
  }

  function exchange(form) {
    if (form.get('client_id') !== APP.id || form.get('client_secret') !== APP.secret) {
      return ok({ error: 'incorrect_client_credentials' })
    }
    const pending = codes.get(form.get('code'))
    codes.delete(form.get('code')) // single use, also when the rest is wrong
    const challenge = createHash('sha256')
      .update(form.get('code_verifier') ?? '')
      .digest('base64url')
    if (!pending || pending.challenge !== challenge || form.get('redirect_uri') !== APP.callback) {
      return ok({ error: 'bad_verification_code' })
    }
    const token = `gho_standin_${randomUUID()}`
    tokens.set(token, pending.developer)
    return ok({ access_token: token, token_type: 'bearer', scope: '' })
  }

  function api(path, authorization) {
    const developer = tokens.get(authorization.replace(/^Bearer /, ''))
    const app = `Basic ${Buffer.from(`${APP.id}:${APP.secret}`).toString('base64')}`
    if (!developer && authorization !== app) {
      return { status: 401, body: { message: 'Bad credentials' } }
    }
    if (path === '/user' && developer) {
      return ok({
        id: 990_000 + developer.number,
        login: developer.login,
        name: `Newcomer ${developer.number}`,
        public_repos: 1,
        created_at: daysAgo(900),
      })
    }
    if (path === '/search/repositories') {
      return ok({ incomplete_results: false, items: projects() })
    }
    if (path === '/search/issues') return ok({ incomplete_results: false, items: [] })
    if (developer && path === `/users/${developer.login}/repos`) return ok(owned(developer))
    if (developer && path === `/users/${developer.login}/events/public`) return ok([])

    const known = [...projects(), ...(developer ? owned(developer) : [])]
    const byId = path.match(/^\/repositories\/(\d+)$/)
    if (byId) {
      const repo = known.find(({ id }) => id === Number(byId[1]))
      return repo ? ok(repo) : NOT_FOUND
    }
    const byName = path.match(/^\/repos\/([^/]+\/[^/]+)(.*)$/)
    if (!byName) return undefined
    const repo = known.find((candidate) => candidate.full_name === byName[1])
    return repo ? aboutRepository(repo, byName[2]) : NOT_FOUND
  }

  function answer(request, { pathname, searchParams }, body) {
    const { method, headers } = request
    if (method === 'GET' && pathname === '/_requests') return ok({ revoked, unknown })
    if (method === 'GET' && pathname === '/login/oauth/authorize') return authorize(searchParams)
    if (method === 'POST' && pathname === '/login/oauth/access_token') {
      return exchange(new URLSearchParams(body))
    }
    const revocation = pathname.match(/^\/applications\/[^/]+\/(grant|token)$/)
    if (method === 'DELETE' && revocation) {
      revoked.push(revocation[1])
      return { status: 204 }
    }
    return method === 'GET' ? api(pathname, headers.authorization ?? '') : undefined
  }

  return createServer(async (request, response) => {
    let body = ''
    for await (const chunk of request) body += chunk
    const url = new URL(request.url, 'http://stand-in')
    let result = answer(request, url, body)
    if (!result) {
      unknown.push(`${request.method} ${url.pathname}`)
      result = { status: 501, body: { message: 'Not known to scripts/e2e-github.mjs' } }
    }
    const raw = typeof result.body === 'string'
    response.writeHead(result.status, {
      ...(result.location && { Location: result.location }),
      ...(result.body && { 'Content-Type': raw ? 'text/plain' : 'application/json' }),
    })
    response.end(raw ? result.body : result.body && JSON.stringify(result.body))
  })
}

if (isMain(import.meta.url)) {
  recordProcess()
  const port = Number(process.argv[2])
  if (!port) {
    console.error('Usage: node scripts/e2e-github.mjs <port>')
    process.exit(2)
  }
  standIn().listen(port, '127.0.0.1')
}

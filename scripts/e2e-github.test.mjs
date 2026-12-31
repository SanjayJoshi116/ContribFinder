import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { after, before, test } from 'node:test'

import { APP, standIn } from './e2e-github.mjs'

const VERIFIER = 'a-verifier'
const CHALLENGE = createHash('sha256').update(VERIFIER).digest('base64url')
const server = standIn()
let base

before(async () => {
  server.listen(0, '127.0.0.1')
  await new Promise((resolve) => server.once('listening', resolve))
  base = `http://127.0.0.1:${server.address().port}`
})
after(() => server.close())

const authorize = (changes = {}) =>
  fetch(
    `${base}/login/oauth/authorize?${new URLSearchParams({
      client_id: APP.id,
      redirect_uri: APP.callback,
      state: 'a-state',
      code_challenge: CHALLENGE,
      code_challenge_method: 'S256',
      ...changes,
    })}`,
    { redirect: 'manual' },
  )

async function newCode() {
  const target = new URL((await authorize()).headers.get('location'))
  assert.equal(target.searchParams.get('state'), 'a-state')
  return target.searchParams.get('code')
}

const exchange = async (code, changes = {}) =>
  (
    await fetch(`${base}/login/oauth/access_token`, {
      method: 'POST',
      body: new URLSearchParams({
        client_id: APP.id,
        client_secret: APP.secret,
        code,
        code_verifier: VERIFIER,
        redirect_uri: APP.callback,
        ...changes,
      }),
    })
  ).json()

const get = (path, token) =>
  fetch(`${base}${path}`, { headers: token ? { Authorization: `Bearer ${token}` } : {} })

const signIn = async () => (await exchange(await newCode())).access_token

for (const [name, changes] of [
  ['another client', { client_id: 'other' }],
  ['another return address', { redirect_uri: 'http://localhost:5174/elsewhere' }],
  ['no state', { state: '' }],
  ['no challenge', { code_challenge: '' }],
]) {
  test(`refuses a sign-in with ${name}`, async () => {
    assert.equal((await authorize(changes)).status, 400)
  })
}

for (const [name, changes] of [
  ['a wrong secret', { client_secret: 'other' }],
  ['a wrong verifier', { code_verifier: 'other' }],
  ['another return address', { redirect_uri: 'http://localhost:5174/elsewhere' }],
]) {
  test(`gives no token for ${name}`, async () => {
    const answer = await exchange(await newCode(), changes)
    assert.ok(answer.error)
    assert.equal(answer.access_token, undefined)
  })
}

test('a code works once', async () => {
  const code = await newCode()
  assert.ok((await exchange(code)).access_token)
  assert.equal((await exchange(code)).error, 'bad_verification_code')
})

test('every sign-in is a new developer with a repository', async () => {
  const users = []
  for (const token of [await signIn(), await signIn()]) {
    const user = await (await get('/user', token)).json()
    const [repo] = await (await get(`/users/${user.login}/repos`, token)).json()
    assert.equal(repo.owner.login, user.login)
    users.push(user)
  }
  assert.notEqual(users[0].id, users[1].id)
  assert.notEqual(users[0].login, users[1].login)
})

test('an unknown token is refused', async () => {
  assert.equal((await get('/user', 'gho_other')).status, 401)
})

test('lists revocations and addresses it does not know', async () => {
  const token = await signIn()
  assert.equal((await get('/repos/stand-in-org/web-tools/readme', token)).status, 404)
  assert.equal((await get('/repos/stand-in-org/web-tools/stargazers', token)).status, 501)
  const revocation = await fetch(`${base}/applications/${APP.id}/grant`, { method: 'DELETE' })
  assert.equal(revocation.status, 204)

  assert.deepEqual(await (await get('/_requests')).json(), {
    revoked: ['grant'],
    unknown: ['GET /repos/stand-in-org/web-tools/stargazers'],
  })
})

import type { Page } from '@playwright/test'

import { expect, test } from './fixtures.ts'
import { standInRequests } from './stand-in.ts'

const signInLink = (page: Page) => page.getByRole('link', { name: 'Continue with GitHub' })

/** Landing on the sign-in page could be a mere change of page, so each test also sends the
 * seeded session again (`signInAs` sets the same cookie as before). */
async function expectSignedOut(page: Page) {
  await page.goto('/app')
  await expect(signInLink(page)).toBeVisible()
}

/** How often the stand-in for GitHub was asked to revoke a user's whole access. */
async function revokedGrants(page: Page) {
  const { revoked } = await standInRequests(page)
  return revoked.filter((kind) => kind === 'grant').length
}

test('logging out ends the session', async ({ page, signInAs }) => {
  await signInAs('e2e-logout')
  await page.goto('/app')
  await page.getByRole('button', { name: 'Log out' }).click()
  await expect(signInLink(page)).toBeVisible()

  await signInAs('e2e-logout')
  await expectSignedOut(page)
})

test('signing out other devices keeps this one', async ({ page, signInAs }) => {
  const account = page.getByRole('heading', { level: 1, name: 'Account' })
  await signInAs('e2e-devices-other')
  await page.goto('/app/account')
  await expect(account).toBeVisible()

  await signInAs('e2e-devices')
  await page.goto('/app/account')
  await page.getByRole('button', { name: 'Sign out other devices' }).click()
  await expect(page.getByText('Your other devices are signed out.')).toBeVisible()
  await page.reload()
  await expect(account).toBeVisible()

  await signInAs('e2e-devices-other')
  await expectSignedOut(page)
})

test('disconnecting GitHub revokes the access and ends the session', async ({ page, signInAs }) => {
  const before = await revokedGrants(page)
  await signInAs('e2e-disconnect')
  await page.goto('/app/account')
  await page.getByRole('button', { name: 'Disconnect GitHub' }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Disconnect' }).click()
  await expect(signInLink(page)).toBeVisible()
  expect(await revokedGrants(page)).toBe(before + 1)

  await signInAs('e2e-disconnect')
  await expectSignedOut(page)
})

test('deleting the account asks first, then revokes the access and ends the session', async ({
  page,
  signInAs,
}) => {
  const before = await revokedGrants(page)
  await signInAs('e2e-delete-account')
  await page.goto('/app/account')
  const dialog = page.getByRole('alertdialog')
  const trigger = page.getByRole('button', { name: 'Delete account' })
  await trigger.click()
  await dialog.getByRole('button', { name: 'Cancel' }).click()
  await expect(dialog).toBeHidden()
  await page.reload()
  await expect(page.getByText('Connected as e2e-delete-account')).toBeVisible()

  await trigger.click()
  await dialog.getByRole('button', { name: 'Delete account' }).click()
  await expect(signInLink(page)).toBeVisible()
  expect(await revokedGrants(page)).toBe(before + 1)

  await signInAs('e2e-delete-account')
  await expectSignedOut(page)
})

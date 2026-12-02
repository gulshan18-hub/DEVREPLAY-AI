import { test, expect } from '@playwright/test'

test('landing page and authentication entry are usable', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /Debugging shouldn't consume/i })).toBeVisible()
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: 'Welcome back' })).toBeVisible()
  await expect(page.getByText('Work email')).toBeVisible()
  await page.getByRole('button', { name: 'Forgot your password?' }).click()
  await expect(page.getByRole('heading', { name: 'Reset your password' })).toBeVisible()
})

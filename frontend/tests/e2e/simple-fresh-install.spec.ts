import { expect, test } from '@playwright/test'

// A fresh install, with no method set for any product type, through the real wiring. It clears a setting every other
// browser test relies on, so it runs in its own project, after all of them (playwright.config.ts).

test('on a fresh install, once the method is picked on the planner, the planner and "This week" show the same figure', async ({ page }) => {
  const { settings } = await (await page.request.get('/api/settings')).json()
  const none = Object.fromEntries(Object.keys(settings.method_by_product.value).map(key => [key, null]))
  const cleared = await page.request.put('/api/settings', { data: { changes: { method_by_product: { value: none } }, note: 'A fresh install for the browser tests' } })
  expect(cleared.status()).toBe(200)

  await page.goto('/')
  const s = page.getByTestId('simple-screen')
  // The sample's week is typed in: 1 unit and 3 people in each shop area. With no method there is no shop area yet.
  await expect(s.getByTestId('simple-people')).toHaveValue('3')
  await expect(s.getByTestId('simple-method-stop')).toContainText('Pick it on the full planner')
  await s.getByTestId('simple-stop-planner').click()
  await expect(page.getByRole('tab', { name: 'Calculate', exact: true })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByLabel('Demand, units a week')).toHaveValue('1')

  // The pick on the planner gives the method's areas; the people typed on "This week" go in each shop area's field.
  await page.getByTestId('method-pick').locator('[data-method="formboard"]').click()
  await expect(page.getByLabel('People, Formboard area')).toHaveValue('3')
  await expect(page.getByLabel('People, Panel area')).toHaveValue('3')
  await expect(page.getByLabel('People, Engineering')).toHaveValue('')
  await expect(page.getByTestId('answer-second')).toContainText('for 1 unit a week.')

  await page.getByRole('tab', { name: 'This week' }).click()
  await expect(s.getByTestId('simple-condition')).toContainText('With 3 people in each shop area, Engineering at its setting')
  await expect(s.getByTestId('answer-second')).toContainText('for 1 unit a week.')
  const value = await s.getByTestId('answer-value').innerText()

  await page.getByRole('tab', { name: 'Calculate', exact: true }).click()
  await expect(page.getByTestId('answer-value')).toHaveText(value)
})

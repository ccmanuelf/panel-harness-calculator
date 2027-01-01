import { expect, test } from '@playwright/test'

// A fresh install, with no method set for any product type, through the real wiring. It clears a setting every other
// browser test relies on, so it runs in its own project, after all of them (playwright.config.ts).

test('on a fresh install, "This week" opens on the sample\'s answer, the planner shows the same, and an edit meets the method stop', async ({ page }) => {
  const { settings } = await (await page.request.get('/api/settings')).json()
  const none = Object.fromEntries(Object.keys(settings.method_by_product.value).map(key => [key, null]))
  const cleared = await page.request.put('/api/settings', { data: { changes: { method_by_product: { value: none } }, note: 'A fresh install for the browser tests' } })
  expect(cleared.status()).toBe(200)

  await page.goto('/')
  const s = page.getByTestId('simple-screen')
  // The sample carries its own method, point-to-point (the owner, Dec 23: "Sample carries method", "Point-to-point"),
  // and its own crew, experienced (Jan 1, 2027: "Sample experienced"), so a first visitor meets its answer, not the
  // method stop: its week (1 unit, 3 people) has units to spare.
  await expect(s.getByTestId('simple-people')).toHaveValue('3')
  await expect(s.getByTestId('answer-second')).toContainText('for 1 unit a week.')
  await expect(s.getByTestId('simple-verdict')).toContainText(/^Yes: [\d.]+ units? a week to spare\./)
  await expect(s.getByTestId('simple-condition')).toContainText('With 3 people in each shop area, Engineering at its setting')
  await expect(s.getByTestId('simple-method-stop')).toHaveCount(0)
  const sampleValue = await s.getByTestId('answer-value').innerText()
  await s.getByTestId('simple-how-toggle').click()
  await expect(s.getByTestId('simple-uses').locator('[data-use="product"]')).toHaveText('Standard panel · Point-to-point wiring (the sample\'s own)')
  await expect(s.getByTestId('simple-uses').locator('[data-use="crew"]')).toHaveText('Experienced (the sample\'s own)')
  await s.getByTestId('simple-open-planner').click()
  await expect(page.getByRole('tab', { name: 'Calculate', exact: true })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByLabel('People, Panel area')).toHaveValue('3')
  await expect(page.getByTestId('method-pick')).toHaveCount(0)
  await expect(page.getByTestId('differences')).toContainText('the sample\'s own, this run only')
  await expect(page.getByTestId('answer-value')).toHaveText(sampleValue)

  // Any edit makes the order the person's own, which needs the configurator's method: the stop, as before.
  await page.getByRole('tab', { name: 'This week' }).click()
  await s.getByTestId('simple-demand').fill('1')
  await expect(s.getByTestId('sample-note')).toHaveText('The system is configurable to be adapted to your custom requirements and shop conditions.')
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

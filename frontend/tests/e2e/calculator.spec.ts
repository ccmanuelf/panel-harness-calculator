import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

// The made-up wire list the README and the backend's known-answer tests use. Its hand-worked answer, with the inputs
// below, is 224.994441 minutes per panel, and the formboard area limits capacity (backend/tests/test_engine.py).
const example = readFileSync(fileURLToPath(new URL('../../../examples/example-wire-list.csv', import.meta.url)), 'utf-8')

test.describe.configure({ mode: 'serial' })

async function fillRun(page: import('@playwright/test').Page, name: string) {
  await page.goto('/')
  await page.getByTestId('run-name').fill(name)
  await page.getByTestId('product-type').selectOption('standard')
  await page.getByTestId('demand').fill('4')
  await page.getByTestId('plan-year').fill('2027')
  for (const area of ['Engineering', 'Formboard area', 'Panel area'])
    await page.getByTestId(`headcount-${area}`).fill('1')
  await page.getByTestId('elevations').fill('2')
  await page.getByTestId('labeling').selectOption('customer_file')
  await page.getByTestId('cutting').selectOption('manual')
  await page.getByTestId('wire-text').fill(example)
}

test('a run stops and says why until a method is set for the product type', async ({ page }) => {
  await fillRun(page, 'Example order 1')
  await page.getByTestId('calculate').click()
  await expect(page.getByText('Method per product type for Standard panel')).toBeVisible()
  await expect(page.getByTestId('result')).toHaveCount(0)
})

test('a configurator (the solo Admin) sets the method, and the setting is saved as a new version', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('tab', { name: 'Settings' }).click()
  const setting = page.getByTestId('setting-method_by_product')
  await setting.getByRole('button', { name: 'Edit' }).click()
  await setting.getByLabel('Value (JSON)').fill(JSON.stringify({ standard: 'formboard', back: 'point_to_point', swing_door: 'point_to_point', side: 'point_to_point', other: 'point_to_point' }))
  await setting.getByLabel('What changed and why').fill('Methods for the example')
  await setting.getByRole('button', { name: 'Save as a new version' }).click()
  await expect(page.getByTestId('settings-version')).toContainText('Version 2')
})

test('the example list gives its known answer, is saved, and exports', async ({ page }) => {
  await fillRun(page, 'Example order 1')
  await page.getByTestId('calculate').click()
  const result = page.getByTestId('result')
  await expect(result.getByTestId('per-unit')).toContainText('224.9944 minutes')
  await expect(result.getByTestId('limit')).toHaveText('Limiting area: Formboard area')
  await expect(result.getByTestId('total-cost')).toBeVisible()
  await expect(result.getByText('Method per product type')).toBeVisible()

  const download = page.waitForEvent('download')
  await result.getByTestId('export-json').click()
  const file = await download
  const handoff = JSON.parse(readFileSync(await file.path(), 'utf-8'))
  expect(JSON.stringify(handoff)).not.toMatch(/"(rate|rates|cost|cost_share|cost_per_unit|total_cost)"/)

  await page.getByRole('tab', { name: 'Saved results' }).click()
  await expect(page.getByTestId('history')).toContainText('Example order 1')
})

test('the last inputs come back after a reload', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByTestId('run-name')).toHaveValue('Example order 1')
  await expect(page.getByTestId('wire-text')).toHaveValue(example)
})

test('a list in meters gives the same answer as the same list in feet', async ({ page }) => {
  await fillRun(page, 'Example order 1 in meters')
  const lines = example.trimEnd().split('\n')
  const header = lines[0]!.split(',')
  const routeColumns = header.flatMap((name, i) => (/^Route/i.test(name) ? [i] : []))
  const inMeters = [lines[0], ...lines.slice(1).map(line => line.split(',').map((cell, i) =>
    routeColumns.includes(i) && cell !== '' ? String(Number(cell) * 0.3048) : cell).join(','))].join('\n')
  await page.getByTestId('wire-text').fill(inMeters)
  await page.getByLabel('Lengths in the wire list').getByText('Meters').click()
  await page.getByTestId('calculate').click()
  await expect(page.getByTestId('result').getByTestId('per-unit')).toContainText('224.9944 minutes')
})

test('the result shows wire in meters at the switch', async ({ page }) => {
  await fillRun(page, 'Example order 1')
  await page.getByTestId('calculate').click()
  const result = page.getByTestId('result')
  await expect(result.getByRole('gridcell', { name: 'ft', exact: true }).first()).toBeVisible()
  await result.getByLabel('Wire lengths in').getByText('Meters').click()
  await expect(result.getByRole('gridcell', { name: 'm', exact: true }).first()).toBeVisible()
  await expect(result.getByRole('gridcell', { name: 'ft', exact: true })).toHaveCount(0)
})

test('typed input stays when another tab is opened', async ({ page }) => {
  await page.goto('/')
  await page.getByTestId('run-name').fill('Typed and not yet sent')
  await page.getByRole('tab', { name: 'Guide' }).click()
  await page.getByRole('tab', { name: 'Calculate' }).click()
  await expect(page.getByTestId('run-name')).toHaveValue('Typed and not yet sent')
})

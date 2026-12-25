import type { Locator, Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { gridCell, pasteInto, typeInCell } from './helpers'

// The wire-list grid (SPEC AC27) through its real wiring: the page, the server's reading of the list, the run and the
// engine. A list pasted into the grid goes to the run as it was pasted; a change in a cell goes as the grid's text,
// which the run reads as the same rows with the one cell changed, so the answer is the one the same list gives as
// text. A cell to check shows red and is named under the grid. Tests share one database with the other files, so
// each sets the method it needs and starts from its own inputs.

const read = (path: string) => readFileSync(fileURLToPath(new URL(path, import.meta.url)), 'utf8')
const EXAMPLE = read('../../../examples/example-wire-list.csv')
const SAMPLE = read('../../src/sample/sample-control-cabinet.csv')

async function setMethod(page: Page) {
  const { settings } = await (await page.request.get('/api/settings')).json()
  const methods = { ...settings.method_by_product.value, standard: 'formboard', back: null, side: null }
  const answer = await page.request.put('/api/settings', { data: { changes: { method_by_product: { value: methods } }, note: 'Method for the browser tests' } })
  expect(answer.status()).toBe(200)
}

async function planner(page: Page, lang: 'en' | 'es' = 'en') {
  await setMethod(page)
  await page.addInitScript(l => localStorage.setItem('language', l), lang)
  await page.goto('/')
  await page.getByRole('tab', { name: lang === 'en' ? 'Calculate' : 'Calcular', exact: true }).click()
  await expect(page.getByTestId('run-form')).toBeVisible()
  if (await page.getByTestId('load-sample').isVisible())
    await page.getByTestId('load-sample').click()
  await page.getByTestId('start-own').click()
  const grid = page.getByTestId('wire-list')
  await expect(grid).toHaveAttribute('data-rows', '0')
  return grid
}

// The live answer's request once it holds this list, and what the server worked out for it.
function previewOf(page: Page, holds: (content: string) => boolean) {
  return page.waitForResponse(async (r) => {
    if (r.request().method() !== 'POST' || !r.url().includes('/api/preview') || !r.ok())
      return false
    return holds(r.request().postDataJSON().wire_list.content)
  })
}

// The grid's first three columns, left to right, by the column number the grid gives each header.
function firstColumns(grid: Locator) {
  return grid.locator('.ag-header-row').first().evaluate(row => [...row.querySelectorAll('.ag-header-cell')]
    .sort((a, b) => Number(a.getAttribute('aria-colindex')) - Number(b.getAttribute('aria-colindex')))
    .map(c => c.getAttribute('col-id')).slice(0, 3))
}

test('a whole list pasted into the grid goes to the run as it was pasted, and shows every row', async ({ page }) => {
  const grid = await planner(page)
  const answer = previewOf(page, c => c === SAMPLE)
  await pasteInto(grid, SAMPLE)
  const sent = (await answer).request().postDataJSON()
  expect(sent.wire_list).toEqual({ format: 'text', content: SAMPLE, filename: '' })
  await expect(grid).toHaveAttribute('data-rows', '430')
  await expect(gridCell(grid, 0, 'from_device')).toHaveText(SAMPLE.split('\n')[1]!.split(',')[0]!)
  await expect(grid.locator('.wg-bad')).toHaveCount(0)
  // The same request straight to the API, as the text box sent it before the grid, gives the same result.
  const direct = await (await page.request.post('/api/preview', { data: sent })).json()
  expect((await (await answer).json()).result).toEqual(direct.result)
})

test('a cleared cell shows red and is named; typed back, every figure is the list\'s own again', async ({ page }) => {
  const grid = await planner(page)
  const pasted = previewOf(page, c => c === EXAMPLE)
  await pasteInto(grid, EXAMPLE)
  const asText = await (await pasted).json()
  await expect(grid).toHaveAttribute('data-rows', '5')
  await expect(page.getByTestId('answer-value')).toBeVisible()
  const first = await page.getByTestId('answer-value').innerText()

  const cleared = previewOf(page, c => c !== EXAMPLE)
  await typeInCell(grid, 0, 'gauge', '')
  const without = await (await cleared).json()
  await expect(gridCell(grid, 0, 'gauge')).toHaveClass(/wg-bad/)
  await expect(page.getByTestId('wire-grid-marks')).toContainText('1 cell to check:')
  await expect(page.getByTestId('wire-grid-mark')).toHaveText('Row 1, Gauge: no gauge, so the row is left out')
  expect(without.result.ignored_rows).toContainEqual(expect.objectContaining({ row: 1 }))

  const back = previewOf(page, c => c !== EXAMPLE && c.split('\n')[1]!.split('\t')[6] === '14')
  await typeInCell(grid, 0, 'gauge', '14')
  const again = await (await back).json()
  await expect(grid.locator('.wg-bad')).toHaveCount(0)
  await expect(page.getByTestId('wire-grid-marks')).toHaveCount(0)
  await expect(page.getByTestId('answer-value')).toHaveText(first)
  // Every figure the list gave as pasted text: the grid's text reads back as the same rows.
  expect(again.result).toEqual(asText.result)
})

test('a cell that is not a number shows red, the run names it, and fixing it brings the answer back', async ({ page }) => {
  const grid = await planner(page)
  await pasteInto(grid, EXAMPLE)
  await expect(page.getByTestId('answer-value')).toBeVisible()
  await typeInCell(grid, 1, 'qty', 'two')
  await expect(gridCell(grid, 1, 'qty')).toHaveClass(/wg-bad/)
  await expect(page.getByTestId('wire-grid-mark')).toHaveText('Row 2, Qty: not a number, so the list can\'t be read until it is fixed')
  await expect(page.getByTestId('problems')).toContainText('Row 2: Qty is not a number')
  await typeInCell(grid, 1, 'qty', '1')
  await expect(page.getByTestId('answer-value')).toBeVisible()
  await expect(grid.locator('.wg-bad')).toHaveCount(0)
})

test('a block of cells copied from a spreadsheet goes in from the focused cell and gives the answer its text gives', async ({ page }) => {
  const grid = await planner(page)
  const block = 'TB1\tK1\t14\t2\t4\nTB2\tK2\t18\t1\t3.5\n'
  await gridCell(grid, 0, 'from_device').click()
  await page.keyboard.press('Escape')
  // The grid's own text of the block, never the sample's list that the page may still be sending as it opens.
  const answer = previewOf(page, c => c.includes('TB2\tK2\t18'))
  await pasteInto(grid, block)
  const sent = await answer
  await expect(grid).toHaveAttribute('data-rows', '2')
  await expect(gridCell(grid, 1, 'route_inside')).toHaveText('3.5')
  const csv = await page.request.post('/api/preview', { data: { ...sent.request().postDataJSON(), wire_list: { format: 'text', filename: '', content: 'From device,To device,Gauge,Qty,Route inside\nTB1,K1,14,2,4\nTB2,K2,18,1,3.5\n' } } })
  expect(csv.status(), await csv.text()).toBe(200)
  const asCsv = await csv.json()
  expect((await sent.json()).result.total_minutes).toBe(asCsv.result.total_minutes)
  expect((await sent.json()).result.drivers).toEqual(asCsv.result.drivers)
})

test('a cell typed over the sample makes the list the person\'s own and takes off the sample\'s name', async ({ page }) => {
  await setMethod(page)
  await page.goto('/')
  await page.getByRole('tab', { name: 'Calculate', exact: true }).click()
  if (await page.getByTestId('load-sample').isVisible())
    await page.getByTestId('load-sample').click()
  await expect(page.getByLabel('Name of this run')).toHaveValue('Sample control cabinet')
  const grid = page.getByTestId('wire-list')
  await expect(grid).toHaveAttribute('data-rows', '430')
  await typeInCell(grid, 0, 'qty', '3')
  await expect(page.getByLabel('Name of this run')).toHaveValue('')
  await expect(page.locator('#run-what')).toHaveValue('')
  await expect(page.getByTestId('sample-note')).toHaveText('The system is configurable to be adapted to your custom requirements and shop conditions.')
})

test('rows are added and removed, and More columns shows the other nine', async ({ page }) => {
  const grid = await planner(page)
  await pasteInto(grid, EXAMPLE)
  await expect(grid).toHaveAttribute('data-rows', '5')
  await expect(grid.locator('.ag-header-cell[col-id="level"]')).toHaveCount(0)
  await page.getByTestId('wire-grid-more').click()
  await expect(page.getByTestId('wire-grid-more')).toHaveAttribute('aria-pressed', 'true')
  await expect(grid.locator('.ag-header-cell[col-id="level"]')).toHaveCount(1)
  await expect.poll(() => firstColumns(grid)).toEqual(['row', 'from_device', 'to_device'])
  // On a wide screen rows keep the approved 32 px.
  expect((await grid.locator('.ag-row[row-index="0"]').first().boundingBox())!.height).toBeLessThan(33)
  await page.getByTestId('wire-grid-add').click()
  await typeInCell(grid, 5, 'from_device', 'TB9')
  await typeInCell(grid, 5, 'to_device', 'K9')
  await typeInCell(grid, 5, 'gauge', '16')
  await expect(grid).toHaveAttribute('data-rows', '6')
  await grid.locator('.ag-row[row-index="0"] [col-id="row"]').first().click()
  await expect(page.getByTestId('wire-grid-remove')).toHaveText('Remove row 1')
  await page.getByTestId('wire-grid-remove').click()
  await expect(grid).toHaveAttribute('data-rows', '5')
  await expect(gridCell(grid, 0, 'from_device')).toHaveText(EXAMPLE.split('\n')[2]!.split(',')[0]!)
})

test('on a phone the grid scrolls sideways in its own box with From device pinned, in Spanish too', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 })
  const grid = await planner(page, 'es')
  await pasteInto(grid, EXAMPLE)
  await expect(grid).toHaveAttribute('data-rows', '5')
  // The Row number comes first and From device next, both pinned, as on a wide screen.
  const order = () => firstColumns(grid)
  await expect.poll(order).toEqual(['row', 'from_device', 'to_device'])
  await page.getByTestId('wire-grid-more').click()
  await expect(grid.locator('.ag-header-cell[col-id="level"]')).toHaveCount(1)
  await expect.poll(order).toEqual(['row', 'from_device', 'to_device'])
  // AG Grid draws pinned columns in their own block of each row, header row included.
  await expect(grid.locator('.ag-header-row .ag-grid-pinned-left-cells .ag-header-cell[col-id="from_device"]')).toContainText('Dispositivo de origen')
  await expect(grid.locator('.ag-header-cell[col-id="gauge"]')).toContainText('Calibre')
  const widths = await page.evaluate(() => {
    const view = document.querySelector('[data-testid="wire-list"] .ag-grid-viewport') as HTMLElement
    return { page: document.documentElement.scrollWidth, screen: document.documentElement.clientWidth, view: view.clientWidth, inside: view.scrollWidth }
  })
  expect(widths.page).toBeLessThanOrEqual(widths.screen)
  expect(widths.inside).toBeGreaterThan(widths.view)
  // Scrolled to the far right, the From device column still shows inside the grid.
  await page.locator('[data-testid="wire-list"] .ag-grid-viewport').evaluate((el) => { el.scrollLeft = el.scrollWidth })
  await expect.poll(() => page.locator('[data-testid="wire-list"] .ag-grid-viewport').evaluate(el => el.scrollLeft)).toBeGreaterThan(0)
  const pinned = grid.locator('.ag-row[row-index="0"] .ag-grid-pinned-left-cells [col-id="from_device"]')
  await expect(pinned).toBeVisible()
  const seen = await page.evaluate(() => {
    const view = document.querySelector('[data-testid="wire-list"] .ag-grid-viewport')!.getBoundingClientRect()
    const cell = document.querySelector('[data-testid="wire-list"] .ag-row[row-index="0"] .ag-grid-pinned-left-cells [col-id="from_device"]')!.getBoundingClientRect()
    return cell.left >= view.left - 1 && cell.right <= view.right + 1
  })
  expect(seen).toBe(true)
  await page.locator('[data-testid="wire-list"] .ag-grid-viewport').evaluate((el) => { el.scrollLeft = 0 })
  // On a phone a person moves to a cell with the keys or by scrolling: here from the pinned From device cell, two
  // cells to the right, which the grid brings out from under the pinned columns.
  const from = gridCell(grid, 0, 'from_device')
  await from.evaluate(el => el.scrollIntoView({ block: 'center' }))
  await from.focus()
  await expect(from).toHaveClass(/ag-cell-focus/)
  const active = () => page.evaluate(() => document.activeElement?.getAttribute('col-id') ?? `${document.activeElement?.tagName}.${document.activeElement?.className}`)
  await page.keyboard.press('ArrowRight')
  await expect.poll(active).toBe('to_device')
  await page.keyboard.press('ArrowRight')
  await expect.poll(active).toBe('gauge')
  await page.keyboard.press('Enter')
  const editor = grid.locator('.ag-cell-editor input, .ag-cell-inline-editing input').first()
  await expect(editor).toBeVisible()
  await editor.fill('')
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('wire-grid-mark')).toHaveText('Fila 1, Calibre: sin calibre, así que la fila queda fuera')
  // Each cell is a tap target on a phone, so its row is 44 px tall (SPEC AC27, the owner's answer of Dec 25).
  expect((await grid.locator('.ag-row[row-index="1"]').first().boundingBox())!.height).toBeGreaterThanOrEqual(43.5)
})

test('a list that can\'t be read shows no rows and takes no edit until a list that can be read is pasted', async ({ page }) => {
  const grid = await planner(page)
  // More filled lines than a list may hold: the server can't read it, and the run's answer says so.
  const tooLong = `From device,To device,Gauge,Qty,Route inside\n${'TB1,K1,14,1,2\n'.repeat(20_001)}`
  await pasteInto(grid, tooLong)
  await expect(page.getByTestId('wire-grid-failed')).toHaveText('The rows can\'t be shown until the list can be read; the answer names why.')
  await expect(grid).toHaveAttribute('data-rows', '0')
  await expect(page.getByTestId('wire-grid-add')).toBeDisabled()
  await gridCell(grid, 0, 'from_device').click()
  await page.keyboard.type('TB9')
  await page.keyboard.press('Enter')
  await expect(grid.locator('.ag-cell-editor input, .ag-cell-inline-editing input')).toHaveCount(0)
  await expect(grid).toHaveAttribute('data-rows', '0')
  // A whole list pasted again is read as usual.
  await pasteInto(grid, EXAMPLE)
  await expect(grid).toHaveAttribute('data-rows', '5')
  await expect(page.getByTestId('wire-grid-failed')).toHaveCount(0)
})

test('when the reading does not come back the grid keeps its rows and says so', async ({ page }) => {
  const grid = await planner(page)
  await pasteInto(grid, EXAMPLE)
  await expect(grid).toHaveAttribute('data-rows', '5')
  await page.route('**/api/wire-list', route => route.fulfill({ status: 503, contentType: 'application/json', body: '{"detail":"Busy"}' }))
  await typeInCell(grid, 0, 'qty', '3')
  await expect(page.getByTestId('wire-grid-failed')).toHaveText('The grid could not read the list just now, so it shows the rows it had. A change in a cell tries again.')
  await expect(grid).toHaveAttribute('data-rows', '5')
  await expect(gridCell(grid, 0, 'qty')).toHaveText('3')
  await page.unroute('**/api/wire-list')
  await typeInCell(grid, 1, 'qty', '2')
  await expect(page.getByTestId('wire-grid-failed')).toHaveCount(0)
})

test('This week takes a list pasted into its grid as the planner does', async ({ page }) => {
  await setMethod(page)
  await page.goto('/')
  const s = page.getByTestId('simple-screen')
  await s.getByTestId('simple-start-own').click()
  const grid = s.getByTestId('simple-wire-list')
  await expect(grid).toHaveAttribute('data-rows', '0')
  const answer = previewOf(page, c => c === EXAMPLE)
  await pasteInto(grid, EXAMPLE)
  expect((await answer).request().postDataJSON().wire_list).toEqual({ format: 'text', content: EXAMPLE, filename: '' })
  await expect(grid).toHaveAttribute('data-rows', '5')
  await typeInCell(grid, 0, 'gauge', '')
  await expect(s.getByTestId('wire-grid-mark')).toHaveText('Row 1, Gauge: no gauge, so the row is left out')
})

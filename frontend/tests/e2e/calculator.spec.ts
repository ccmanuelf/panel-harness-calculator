import type { Locator, Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { pasteInto } from './helpers'

// The calculator through its real wiring: the page, the API, the engine and the SQLite file, started by
// playwright.config.ts on a database of its own. The worked example is the User Guide's first one: the made-up list
// examples/example-wire-list.csv, formboard, 4 units a week, one person per area, 2 estimated elevations.
// Tests share that database, so none relies on what another saved: each starts from the sample or from its own inputs.

const EXAMPLE = readFileSync(fileURLToPath(new URL('../../../examples/example-wire-list.csv', import.meta.url)), 'utf8')

// Spec S1: no product type has a default method, so a run stops until one is set. The tests set it for the standard
// panel through the API, as a PowerUser or Admin would in Settings, and leave the back and side panels unset for the
// S1 tests (English and Spanish).
async function setMethod(page: Page) {
  const { settings } = await (await page.request.get('/api/settings')).json()
  const methods = { ...settings.method_by_product.value, standard: 'formboard', back: null, side: null }
  const answer = await page.request.put('/api/settings', { data: { changes: { method_by_product: { value: methods } }, note: 'Method for the browser tests' } })
  expect(answer.status()).toBe(200)
}

async function open(page: Page, units: 'us' | 'metric' = 'us') {
  await setMethod(page)
  await page.addInitScript(u => localStorage.setItem('units', u), units)
  await page.goto('/')
  // The app opens on the simple first screen (This week); the full planner is the Calculate tab.
  await page.getByRole('tab', { name: 'Calculate', exact: true }).click()
  await expect(page.getByTestId('run-form')).toBeVisible()
}

// The sample, whatever the page opened with: a returning user gets their last inputs instead.
async function toSample(page: Page) {
  if (await page.getByTestId('load-sample').isVisible())
    await page.getByTestId('load-sample').click()
  await expect(page.getByTestId('start-own')).toBeVisible()
}

async function startEmpty(page: Page) {
  await toSample(page)
  await page.getByTestId('start-own').click()
  await expect(page.getByTestId('wire-list')).toHaveAttribute('data-rows', '0')
}

async function typeTheGuideExample(page: Page) {
  await page.getByLabel('Name of this run').fill('Example order 1')
  await pasteInto(page.getByTestId('wire-list'), EXAMPLE)
  await page.getByLabel('Route lengths in').selectOption('ft')
  await page.getByLabel('Demand, units a week').fill('4')
  await page.getByLabel('Plan year').fill('2027')
  for (const area of ['Engineering', 'Formboard area', 'Panel area'])
    await page.getByLabel(`People, ${area}`).fill('1')
  await page.getByLabel('Estimated elevations').fill('2')
}

test('a new person meets the sample with its note, and any change makes it their own', async ({ page }) => {
  await open(page)
  await toSample(page)
  await expect(page.getByTestId('sample-note')).toContainText('Sample: a 500-wire control cabinet.')
  await expect(page.getByTestId('sample-note')).toContainText('Based on a published industry study of control cabinet manufacturing')
  await expect(page.getByTestId('answer-value')).toBeVisible()
  await expect(page.getByTestId('guide-hint')).toContainText('sample wire list')
  await expect(page.getByTestId('answer-product')).toHaveText('For: Control cabinet, model CC-500 · Made-up product for the published sample cabinet')
  // The sample carries its own method, point-to-point, though this site set formboard, and says so (the owner, Dec 23).
  await expect(page.getByTestId('differences')).toContainText('the sample\'s own, this run only')
  await expect(page.getByLabel('People, Formboard area')).toHaveCount(0)

  await page.getByLabel('Demand, units a week').fill('2')
  await expect(page.getByTestId('sample-note')).toHaveText('The system is configurable to be adapted to your custom requirements and shop conditions.')
  await expect(page.getByTestId('load-sample')).toBeVisible()
})

// A wire list of the person's own takes off the sample's name, product and description, so the run is not saved or
// exported as the sample; a name they typed stays.
test('a wire list pasted over the sample takes off its name, and the run is saved under no sample name', async ({ page }) => {
  await open(page)
  await toSample(page)
  await expect(page.getByLabel('Name of this run')).toHaveValue('Sample control cabinet')
  await pasteInto(page.getByTestId('wire-list'), EXAMPLE)
  await expect(page.getByLabel('Name of this run')).toHaveValue('')
  await expect(page.locator('#run-what')).toHaveValue('')
  await expect(page.locator('#run-description')).toHaveValue('')
  await expect(page.getByTestId('answer-value')).toBeVisible()
  const saving = page.waitForResponse(answer => answer.request().method() === 'POST' && answer.url().includes('/api/runs'))
  await page.getByTestId('save').click()
  const saved = await (await saving).json()
  // A blank name is stored as "" and comes back as the page's word for a nameless run (words.UNTITLED).
  expect(saved.name).toBe('Untitled run')
})

test('a wire list chosen as a file over the sample takes off its name too', async ({ page }) => {
  await open(page)
  await toSample(page)
  await page.getByTestId('wire-file').setInputFiles(fileURLToPath(new URL('../../../examples/example-wire-list.csv', import.meta.url)))
  await expect(page.getByTestId('file-chosen')).toBeVisible()
  await expect(page.getByLabel('Name of this run')).toHaveValue('')
})

test('a name typed over the sample\'s stays when the wire list is replaced', async ({ page }) => {
  await open(page)
  await toSample(page)
  await page.getByLabel('Name of this run').fill('Pump skid order')
  await pasteInto(page.getByTestId('wire-list'), EXAMPLE)
  await expect(page.getByLabel('Name of this run')).toHaveValue('Pump skid order')
})

test('a product type with no method stops the run; the Admin picks the method right there', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  await pasteInto(page.getByTestId('wire-list'), EXAMPLE)
  await page.getByTestId('run-form').getByLabel('Product type', { exact: true }).selectOption({ label: 'Back panel' })
  const problems = page.getByTestId('problems')
  await expect(problems).toContainText('Method per product type for Back panel is not set.')
  // The answer card names the reason too, so it is seen without scrolling.
  await expect(page.getByTestId('answer-empty')).toHaveText('Method per product type for Back panel is not set.')
  await page.getByTestId('method-pick').getByRole('button', { name: 'Point-to-point wiring' }).click()
  await expect(page.getByTestId('answer-value')).toBeVisible()
  await expect(problems).toHaveCount(0)
  // The pick was saved as a settings version with a note that says where it came from. Other tests save versions
  // on the same database at the same time, so the pick's version is looked for, not assumed to be the newest.
  const versions: { note?: string | null }[] = await (await page.request.get('/api/settings/versions')).json()
  expect(versions.some(v => (v.note ?? '').includes('Back panel'))).toBe(true)
})

test('on the Spanish page too, a product type with no method stops the run and the Admin picks it there', async ({ page }) => {
  await setMethod(page)
  await page.addInitScript(() => localStorage.setItem('language', 'es'))
  await page.goto('/')
  await page.getByRole('tab', { name: 'Calcular', exact: true }).click()
  await expect(page.getByTestId('run-form')).toBeVisible()
  await startEmpty(page)
  await pasteInto(page.getByTestId('wire-list'), EXAMPLE)
  await page.locator('#run-product').selectOption('side')
  await expect(page.getByTestId('problems')).toContainText('Falta el método para el tipo de producto Panel lateral.')
  // The pick shows from the server's code, not its words, so it shows in Spanish as in English.
  await page.getByTestId('method-pick').locator('[data-method="formboard"]').click()
  await expect(page.getByTestId('answer-value')).toBeVisible()
  await expect(page.getByTestId('problems')).toHaveCount(0)
  // The changed setting names the method in Spanish too, as the settings page does.
  await expect(page.getByTestId('differences')).toContainText('→ Arnés en formboard')
  // The pick's note is saved in English and reads in Spanish, and so does who saved it.
  const versions: { note?: string | null }[] = await (await page.request.get('/api/settings/versions')).json()
  expect(versions.some(v => v.note === 'Method for Side panel: Formboard harness, picked on the Calculate screen')).toBe(true)
  await page.getByRole('tab', { name: 'Ajustes' }).click()
  await expect(page.getByText('Método para Panel lateral: Arnés en formboard, elegido en la pantalla Calcular').first()).toBeVisible()
  await expect(page.getByText(/por el usuario individual/).first()).toBeVisible()
  await expect(page.getByText(/Solo user|seed file/)).toHaveCount(0)
})

test('on the Spanish page, the settings read in Spanish, the words inside their values too', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('language', 'es'))
  await page.goto('/')
  await page.getByRole('tab', { name: 'Ajustes' }).click()
  const defaults = page.getByTestId('setting-run_defaults')
  await expect(defaults).toContainText('Un campo en blanco en la pantalla Calcular')
  await expect(defaults).toContainText('Tipo de producto')
  await expect(defaults).not.toContainText('Product type')
  await expect(page.getByTestId('setting-product_types')).toContainText('Puerta abatible')
  await expect(page.getByTestId('setting-area_map')).toContainText('Ingeniería')
  await expect(page.getByTestId('setting-methods')).toContainText('Prueba de continuidad')
})

for (const [language, line] of [['en', 'Made by Manuel Campos for the manufacturing industry'], ['es', 'Hecho por Manuel Campos para la industria manufacturera']] as const) {
  test(`the footer names the author and the industry, and no licences, in ${language}`, async ({ page }) => {
    await page.addInitScript(l => localStorage.setItem('language', l), language)
    await page.goto('/')
    await expect(page.getByRole('contentinfo')).toHaveText(line)
  })
}

test('a percent work line names the stages it is a share of, as the reports print it', async ({ page }) => {
  await open(page)
  await toSample(page)
  // The untouched sample runs on its own method, point-to-point; a typed value makes it the person's own, on the site's
  // formboard method, whose lines these are.
  await page.getByLabel('Demand, units a week').fill('1')
  await expect(page.getByLabel('People, Formboard area')).toBeVisible()
  const lines = page.getByTestId('lines')
  await page.getByTestId('lines-section').getByTestId('fold-toggle').click()
  await expect(lines.locator('[data-step="visual_inspection"] td').nth(3)).toHaveText('% of Assembly')
  await expect(lines.locator('[data-step="visual_inspection_mounting"] td').nth(3)).toHaveText('% of Assembly + Mounting')
})

test('on the Spanish page, a percent work line names its stages in Spanish, with no "Percent" left', async ({ page }) => {
  await setMethod(page)
  await page.addInitScript(() => localStorage.setItem('language', 'es'))
  await page.goto('/')
  await page.getByRole('tab', { name: 'Calcular', exact: true }).click()
  await expect(page.getByTestId('run-form')).toBeVisible()
  await toSample(page)
  // As above: the person's own order, on the site's formboard method.
  await page.locator('#run-demand').fill('1')
  await expect(page.getByLabel('Personas, Área de formboard')).toBeVisible()
  const lines = page.getByTestId('lines')
  await page.getByTestId('lines-section').getByTestId('fold-toggle').click()
  await expect(lines.locator('[data-step="visual_inspection"] td').nth(2)).toHaveText('Inspección visual')
  await expect(lines.locator('[data-step="visual_inspection"] td').nth(3)).toHaveText('% de Ensamble')
  await expect(lines.locator('[data-step="unit_weighed"] td').nth(3)).toHaveText('% de Ensamble')
  await expect(lines.locator('[data-step="visual_inspection_mounting"] td').nth(3)).toHaveText('% de Ensamble + Montaje')
  await expect(lines).not.toContainText('Percent')
})

test('on the Spanish page, a setting\'s edit box shows its shipped note in Spanish, and saves it as shipped unless changed', async ({ page }) => {
  const shipped = JSON.parse(readFileSync(fileURLToPath(new URL('../../src/locales/en.json', import.meta.url)), 'utf8')).words.setting.run_defaults.note
  const spanish = JSON.parse(readFileSync(fileURLToPath(new URL('../../src/locales/es.json', import.meta.url)), 'utf8')).words.setting.run_defaults.note
  await page.addInitScript(() => localStorage.setItem('language', 'es'))
  await page.goto('/')
  await page.getByRole('tab', { name: 'Ajustes' }).click()
  const defaults = page.getByTestId('setting-run_defaults')
  // The save is answered here, not by the server, so the shared store the other tests read stays as shipped.
  const sent: { changes: Record<string, { note?: string }> }[] = []
  await page.route(url => url.pathname === '/api/settings', async (route) => {
    if (route.request().method() !== 'PUT')
      return route.continue()
    sent.push(route.request().postDataJSON())
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ version: 1 }) })
  })
  await defaults.getByRole('button').first().click()
  await expect(page.locator('#note-run_defaults')).toHaveValue(spanish)
  await defaults.locator('.obtn.primary').click()
  await expect.poll(() => sent.length).toBe(1)
  expect(sent[0]!.changes.run_defaults!.note).toBe(shipped)
  await defaults.getByRole('button').first().click()
  await page.locator('#note-run_defaults').fill('Nuestra propia nota.')
  await defaults.locator('.obtn.primary').click()
  await expect.poll(() => sent.length).toBe(2)
  expect(sent[1]!.changes.run_defaults!.note).toBe('Nuestra propia nota.')
})

test('the guide\'s first worked example, typed into the page, gives the guide\'s answers while typing', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  await typeTheGuideExample(page)
  await expect(page.getByTestId('answer-value')).toHaveText('29.81')
  await expect(page.getByTestId('answer-second')).toHaveText('Limited by Formboard area: 0.2 people needed there for 4 units a week.')
  await expect(page.getByTestId('answer-product')).toHaveText('The run names no panel or product')
  await expect(page.getByTestId('areas').locator('tr[data-area="Engineering"] [data-col="units-week"]')).toHaveText('31.14')
  await expect(page.locator('[data-fact="wire"]')).toContainText('25.85')
  await expect(page.locator('[data-fact="ties"]')).toContainText('69')
  await expect(page.locator('[data-fact="cost"]')).toContainText('67.98')
  // Nothing is saved until Save, so there are no exports yet.
  await expect(page.getByTestId('exports')).toHaveCount(0)
})

test('the math view writes out every number, and See the math lands below the slim answer bar', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  await typeTheGuideExample(page)
  await expect(page.getByTestId('answer-value')).toHaveText('29.81')
  const math = page.getByTestId('math')
  // Folded until asked for; See the math opens it and takes the reader there
  await expect(math.getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
  await expect(math.getByTestId('math-body')).toBeHidden()
  await page.getByTestId('see-math').click()
  await expect(math.getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'true')
  await expect(math.getByTestId('math-body')).toBeVisible()
  const heading = math.getByRole('heading', { name: 'The math behind every number' })
  await expect(heading).toBeFocused()
  await expect.poll(async () => (await heading.boundingBox())!.y).toBeGreaterThanOrEqual(44)
  expect(await math.getByTestId('math-step').count()).toBeGreaterThan(10)
  await expect(math).toContainText('Units per week, limiting area = smaller of ((Units per week, Engineering), (Units per week, Formboard area), (Units per week, Panel area))')
  await expect(math).toContainText('= smaller of ((31.14), (29.81), (40.69)) = 29.81')
})

test('the answer leads and the working detail starts folded, each section one press away', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  await typeTheGuideExample(page)
  await expect(page.getByTestId('answer-value')).toHaveText('29.81')
  // The answer and the areas beside it stay in view
  await expect(page.getByTestId('areas-panel')).toBeVisible()
  for (const section of ['math', 'areas-section', 'ramp-section', 'material-section', 'lines-section', 'counts-section']) {
    const toggle = page.getByTestId(section).getByTestId('fold-toggle')
    await expect(toggle).toHaveAttribute('aria-expanded', 'false')
    await expect(page.locator(`[id="${await toggle.getAttribute('aria-controls')}"]`)).toBeHidden()
  }
  // The tables follow the report's order: capacity, material, labor, then the counts both come from.
  const order = await page.getByTestId('result').locator('section[data-testid$="-section"]').evaluateAll(all => all.map(e => e.getAttribute('data-testid')))
  expect(order).toEqual(['areas-section', 'ramp-section', 'material-section', 'lines-section', 'counts-section'])
  // The button names its section for a screen reader, and opens and closes from the keyboard
  await expect(page.getByRole('button', { name: 'Show Material per unit' })).toHaveCount(1)
  const material = page.getByTestId('material-section').getByTestId('fold-toggle')
  await material.focus()
  await page.keyboard.press('Enter')
  await expect(material).toHaveAttribute('aria-expanded', 'true')
  await expect(page.getByTestId('material').locator('tbody tr').first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Hide Material per unit' })).toBeFocused()
  await page.keyboard.press('Space')
  await expect(page.getByTestId('material')).toBeHidden()
  // Opening one leaves the others as they were
  await expect(page.getByTestId('lines-section').getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
})

test('with every section folded, the defaults taken, every warning and what the run changed stay in view', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  // The guide's list with one row whose terminal code is not in the lookup, and one setting changed for this run
  await pasteInto(page.getByTestId('wire-list'), `${EXAMPLE.trimEnd()}\nTB1,5,XYZ-99,K3,A1,FERR-18,18,BLU,1,3,0,G1,,\n`)
  await page.getByTestId('add-change').click()
  await page.locator('#one-key-0').selectOption({ label: 'Tie waste' })
  await page.locator('#one-value-0').fill('12')
  await expect(page.getByTestId('answer-value')).toBeVisible()
  const toggles = page.getByTestId('fold-toggle')
  expect(await toggles.count()).toBe(6)
  for (const toggle of await toggles.all())
    await expect(toggle).toHaveAttribute('aria-expanded', 'false')
  await expect(page.getByTestId('defaults-used')).toBeVisible()
  await expect(page.getByTestId('warnings')).toBeVisible()
  await expect(page.getByTestId('warnings').getByText(/XYZ-99/)).toBeVisible()
  await expect(page.getByTestId('differences')).toBeVisible()
  await expect(page.getByTestId('differences').getByText(/Tie waste.*12.*this run only/)).toBeVisible()
})

test('the units switch shows wire in meters, and a new list follows it', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  await typeTheGuideExample(page)
  const wire = page.locator('[data-fact="wire"]')
  await expect(wire).toContainText('25.85')
  await page.getByRole('button', { name: 'Meters', exact: true }).click()
  // 25.85 ft × 0.3048 = 7.88 m; the list typed in feet keeps its own unit.
  await expect(wire).toContainText('7.88')
  await expect(wire).toContainText('m')
  await expect(page.getByLabel('Route lengths in')).toHaveValue('ft')
  await expect(page.getByTestId('answer-value')).toHaveText('29.81')

  await page.getByTestId('clear').click()
  await page.getByTestId('clear-yes').click()
  await expect(page.getByLabel('Route lengths in')).toHaveValue('m')
})

test('a field that is not a number is named, and nothing is sent', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  await pasteInto(page.getByTestId('wire-list'), EXAMPLE)
  await expect(page.getByTestId('answer-value')).toBeVisible()
  let calls = 0
  page.on('request', (request) => {
    if (request.method() === 'POST' && /\/api\/(preview|runs)/.test(request.url()))
      calls += 1
  })
  await page.getByLabel('Demand, units a week').fill('four')
  await expect(page.getByTestId('problems')).toContainText('Demand, units a week is not a number.')
  await expect(page.getByTestId('answer-empty')).toBeVisible()
  expect(calls).toBe(0)
})

test('each saved result opens with its detail folded, whatever was open on the one before', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  await typeTheGuideExample(page)
  for (const [i, name] of ['Fold check A', 'Fold check B'].entries()) {
    // A change to an input as well as the name, so the second run is a new result to save
    await page.getByLabel('Demand, units a week').fill(['4', '5'][i])
    await page.getByLabel('Name of this run').fill(name)
    await page.getByTestId('save').click()
    await expect(page.getByTestId('save')).toHaveText('Saved')
  }
  await page.getByRole('tab', { name: 'Saved results' }).click()
  const list = page.getByTestId('saved-list')
  const saved = page.getByTestId('saved-result')
  await list.locator('tr', { hasText: 'Fold check A' }).getByRole('button', { name: /^Open result/ }).click()
  await saved.getByTestId('math').getByTestId('fold-toggle').click()
  await expect(saved.getByTestId('math-body')).toBeVisible()
  await list.locator('tr', { hasText: 'Fold check B' }).getByRole('button', { name: /^Open result/ }).click()
  await expect(saved.getByTestId('math').getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
  await expect(saved.getByTestId('math-body')).toBeHidden()
})

test('a run is saved once, listed, opens again from Saved results and exports copies of itself', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  await typeTheGuideExample(page)
  await page.getByLabel('Name of this run').fill('Saved once')
  await expect(page.getByTestId('answer-value')).toHaveText('29.81')
  const save = page.getByTestId('save')
  await save.click()
  const exports = page.getByTestId('exports')
  await expect(exports).toBeVisible()
  // Saved: the button says so and waits for a change, so a second press cannot store the run twice; the exports sit
  // under the answer, where the guide line says they are, in view without scrolling.
  await expect(save).toHaveText('Saved')
  await expect(save).toBeDisabled()
  await expect(exports).toBeInViewport()
  await expect(page.getByTestId('guide-hint')).toContainText('The exports are under the answer')
  const answerBox = (await page.getByTestId('answer-card').boundingBox())!
  expect((await exports.boundingBox())!.y).toBeGreaterThan(answerBox.y + answerBox.height - 1)

  const downloads: Record<string, Buffer> = {}
  for (const kind of ['pdf', 'xlsx', 'csv', 'json']) {
    const waiting = page.waitForEvent('download')
    await exports.locator(`[data-format="${kind}"]`).click()
    const file = await waiting
    downloads[kind] = readFileSync((await file.path())!)
  }
  expect(downloads.pdf!.subarray(0, 5).toString()).toBe('%PDF-')
  expect(downloads.xlsx!.subarray(0, 2).toString()).toBe('PK')
  expect(downloads.csv!.toString('utf8')).toContain('Saved once')
  const handoff = JSON.parse(downloads.json!.toString('utf8'))
  expect(handoff.conventions_version).toBe('1.4')
  expect(handoff.format_version).toBe(2)
  // The capacity block carries the answer the page showed: 29.81 units a week, limited by the Formboard area.
  expect(handoff.capacity.limiting_area).toBe('Formboard area')
  expect(handoff.capacity.units_per_week.toFixed(2)).toBe('29.81')
  // The hand-off file carries no rate or cost, whoever saved the run.
  expect(JSON.stringify(handoff)).not.toMatch(/"(?:[a-z]+_)*(?:cost|costs|price|rate|rates)(?:_[a-z]+)*":/i)

  // A change makes it a new answer to save.
  await page.getByLabel('Demand, units a week').fill('5')
  await expect(save).toHaveText('Save')
  await expect(save).toBeEnabled()

  await page.getByRole('tab', { name: 'Saved results' }).click()
  const list = page.getByTestId('saved-list')
  await expect(list.locator('tr', { hasText: 'Saved once' })).toHaveCount(1)
  await expect(list.locator('tr', { hasText: 'Saved once' })).not.toContainText('Solo user')
  await list.locator('tr', { hasText: 'Saved once' }).getByRole('button', { name: /^Open result/ }).click()
  await expect(page.getByTestId('saved-meta')).toContainText('Run on this computer')
  await expect(page.locator('[data-testid="answer-value"]:visible')).toHaveText('29.81')
})

test('clearing your own inputs asks first; Keep editing keeps them, and Undo brings them back', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  await pasteInto(page.getByTestId('wire-list'), EXAMPLE)
  await page.getByTestId('clear').click()
  await expect(page.getByTestId('clear-keep')).toBeFocused()
  await page.getByTestId('clear-keep').click()
  await expect(page.getByTestId('wire-list')).toHaveAttribute('data-rows', '5')

  await page.getByTestId('clear').click()
  await page.getByTestId('clear-yes').click()
  await expect(page.getByTestId('wire-list')).toHaveAttribute('data-rows', '0')
  await page.getByTestId('undo-note').getByRole('button', { name: /Undo/ }).click()
  await expect(page.getByTestId('wire-list')).toHaveAttribute('data-rows', '5')
})

test('the defaults a run used are named, with their values, and a blank field shows its default', async ({ page }) => {
  await open(page)
  await startEmpty(page)
  await pasteInto(page.getByTestId('wire-list'), EXAMPLE)
  await expect(page.getByLabel('Demand, units a week')).toHaveAttribute('placeholder', 'Default: 1')
  const used = page.getByTestId('defaults-used')
  await expect(used.locator('[data-default="demand"]')).toContainText('1 unit a week')
  await expect(used.locator('[data-default="headcount:Panel area"]')).toContainText('1 person assigned')
  await expect(used.locator('[data-default="labeling"]')).toContainText('Customer file')
})

test('solo mode asks no one to sign in, and the reports say the run was made on this computer', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('tab', { name: 'Calculate', exact: true })).toBeVisible()
  await expect(page.getByTestId('sign-in')).toHaveCount(0)
  await expect(page.getByTestId('who')).toHaveText('Solo mode: you are Admin')
})

test('the guide opens in both languages, with its PowerUser and Admin part for the Admin', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('tab', { name: 'Guide' }).click()
  await expect(page.getByTestId('guide')).toContainText('Expect minutes per unit: 224.9944')
  await expect(page.getByTestId('guide')).toContainText('For PowerUser and Admin')
  await page.getByRole('button', { name: 'Spanish' }).click()
  await page.getByRole('tab', { name: 'Guía' }).click()
  await expect(page.getByTestId('guide')).toContainText('Esperado minutos por unidad: 224.9944')
  await expect(page.getByTestId('guide')).toContainText('Para Usuario avanzado y Administrador')
})

test('in Spanish the page speaks as usted and names the roles in words', async ({ page }) => {
  await open(page)
  await page.getByRole('button', { name: 'Spanish' }).click()
  await startEmpty(page)
  await expect(page.getByTestId('guide-hint')).toContainText('pegue la lista de cables')
  await expect(page.getByTestId('who')).toHaveText('Modo individual: usted es Administrador')
})

test('the slim answer bar shows once the big number scrolls out of view', async ({ page }) => {
  await open(page)
  await toSample(page)
  await expect(page.getByTestId('answer-value')).toBeVisible()
  const slim = page.locator('.slim')
  await expect(slim).not.toHaveClass(/show/)
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight))
  await expect(slim).toHaveClass(/show/)
  await expect(slim.getByRole('button')).toContainText(await page.getByTestId('answer-value').innerText())
})

test('the motion switch turns animation off', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Motion', exact: true }).click()
  await expect(page.locator('html')).toHaveAttribute('data-motion', 'off')
})

test.describe('on a device set to reduced motion', () => {
  test.use({ reducedMotion: 'reduce' })

  test('the motion switch starts off', async ({ page }) => {
    await page.goto('/')
    await expect(page.locator('html')).toHaveAttribute('data-motion', 'off')
  })
})

// On a failure, name the elements that reach past the screen's edge, so the cause is in the report.
async function overflowing(page: Page) {
  return page.evaluate(() => {
    const width = document.documentElement.clientWidth
    const over = document.documentElement.scrollWidth - width
    const buttons = [...document.querySelectorAll('button, a.obtn, label.obtn')]
      .filter(el => (el as HTMLElement).offsetParent !== null && !el.closest('.scroll') && !el.closest('.slim'))
      .filter(el => el.getBoundingClientRect().right > width + 0.5)
      .map(el => `${el.tagName.toLowerCase()}[${el.getAttribute('data-testid') ?? el.textContent?.trim().slice(0, 30)}]`)
    return { over, buttons }
  })
}

// Opens every folded section inside where, so a width check also covers the open math and tables.
async function openEveryFold(where: Locator) {
  for (const toggle of await where.getByTestId('fold-toggle').all()) {
    if (await toggle.getAttribute('aria-expanded') === 'false')
      await toggle.click()
    await expect(toggle).toHaveAttribute('aria-expanded', 'true')
  }
}

test.describe('at phone width', () => {
  test.use({ viewport: { width: 390, height: 900 } })

  for (const language of ['English', 'Spanish']) {
    test(`the Run screen, with an answer saved, never scrolls sideways and no button passes the edge, in ${language}`, async ({ page }) => {
      await open(page)
      if (language === 'Spanish')
        await page.getByRole('button', { name: 'Spanish' }).click()
      await toSample(page)
      await expect(page.getByTestId('answer-value')).toBeVisible()
      await page.getByTestId('save').click()
      await expect(page.getByTestId('exports')).toBeVisible()
      expect(await overflowing(page)).toEqual({ over: 0, buttons: [] })
      // Opened, the math and the tables fit too, with the buttons now reading Hide
      await openEveryFold(page.getByTestId('result'))
      await expect(page.getByTestId('math').getByTestId('fold-toggle')).toHaveText(language === 'English' ? 'Hide how this was calculated' : 'Ocultar cómo se calculó')
      expect(await overflowing(page)).toEqual({ over: 0, buttons: [] })
      // The product type's shown choice fits inside its box, whole.
      const cut = await page.locator('#run-product').evaluate((el: HTMLSelectElement) => {
        const pen = document.createElement('canvas').getContext('2d')!
        const cs = getComputedStyle(el)
        pen.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`
        const room = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)
        return pen.measureText(el.options[el.selectedIndex].text).width - room
      })
      expect(cut).toBeLessThanOrEqual(0)
      // Made their own, the bar gains Load the sample and Clear, and Clear's question sits in the same bar.
      await page.locator('#run-demand').fill('2')
      await page.getByTestId('clear').click()
      await expect(page.getByTestId('clear-question')).toBeVisible()
      expect(await overflowing(page)).toEqual({ over: 0, buttons: [] })
    })
  }

  test('Saved results keep Open in view, and Settings does not scroll sideways', async ({ page }) => {
    await open(page)
    await toSample(page)
    await page.getByTestId('save').click()
    await expect(page.getByTestId('save')).toHaveText('Saved')
    await page.getByRole('tab', { name: 'Saved results' }).click()
    const openButton = page.getByRole('button', { name: /^Open result/ }).first()
    await expect(openButton).toBeVisible()
    expect((await openButton.boundingBox())!.x + (await openButton.boundingBox())!.width).toBeLessThanOrEqual(390)
    await openButton.click()
    await expect(page.getByTestId('saved-result')).toBeVisible()
    expect(await overflowing(page)).toEqual({ over: 0, buttons: [] })
    await openEveryFold(page.getByTestId('saved-result'))
    expect(await overflowing(page)).toEqual({ over: 0, buttons: [] })
    await page.getByRole('tab', { name: 'Settings' }).click()
    await expect(page.getByTestId('settings-version')).toBeVisible()
    expect(await overflowing(page)).toEqual({ over: 0, buttons: [] })
  })

  test('the app bar keeps its controls on one row, the units switch included', async ({ page }) => {
    await page.goto('/')
    await expect(page.getByTestId('units')).toBeVisible()
    const controls = page.getByTestId('shell-controls').locator(':scope > *')
    const middles = await controls.evaluateAll(items => items.map((item) => {
      const box = item.getBoundingClientRect()
      return box.top + box.height / 2
    }))
    expect(Math.max(...middles) - Math.min(...middles)).toBeLessThan(2)
    const right = await controls.evaluateAll(items => Math.max(...items.map(item => item.getBoundingClientRect().right)))
    expect(right).toBeLessThanOrEqual(390)
  })
})

test.describe('at the narrowest phone width', () => {
  test.use({ viewport: { width: 320, height: 800 } })

  for (const language of ['English', 'Spanish']) {
    test(`the page never scrolls sideways, in ${language}`, async ({ page }) => {
      await open(page)
      if (language === 'Spanish')
        await page.getByRole('button', { name: 'Spanish' }).click()
      await expect(page.getByTestId('run-form')).toBeVisible()
      // The units switch moves from the app bar to the tab row here, and still works.
      await expect(page.getByTestId('units')).toBeHidden()
      await expect(page.getByTestId('units-narrow')).toBeVisible()
      expect(await overflowing(page)).toEqual({ over: 0, buttons: [] })
    })
  }
})

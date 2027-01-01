import type { Locator, Page } from '@playwright/test'
import { expect, test } from '@playwright/test'

// The simple first screen through its real wiring: the page, the planner's live-answer route, the engine and the
// SQLite file. It opens first, for every role; its answer is the planner's for the same order, which "Open the full
// planner" carries over. Tests share one database with the other files, so each sets the method it needs, as
// calculator.spec.ts does, and none relies on what another saved.

async function setMethod(page: Page) {
  const { settings } = await (await page.request.get('/api/settings')).json()
  const methods = { ...settings.method_by_product.value, standard: 'formboard', back: null, side: null }
  const answer = await page.request.put('/api/settings', { data: { changes: { method_by_product: { value: methods } }, note: 'Method for the browser tests' } })
  expect(answer.status()).toBe(200)
}

const screen = (page: Page) => page.getByTestId('simple-screen')

async function openHow(where: Locator) {
  const toggle = where.getByTestId('simple-how-toggle')
  if (await toggle.getAttribute('aria-expanded') === 'false')
    await toggle.click()
  await expect(toggle).toHaveAttribute('aria-expanded', 'true')
}

// The answer once it is the one for this demand: the line under the number names the demand it was worked for.
async function answerFor(page: Page, demand: string) {
  const s = screen(page)
  const unit = demand === '1' ? 'unit' : 'units'
  await expect(s.getByTestId('answer-second')).toContainText(`for ${demand} ${unit} a week.`)
  return s.getByTestId('answer-value').innerText()
}

test('the app opens on the simple first screen with the sample on its own method, and its answer is the planner\'s', async ({ page }) => {
  await setMethod(page)
  await page.goto('/')
  await expect(page.getByRole('tab', { name: 'This week' })).toHaveAttribute('aria-selected', 'true')
  const s = screen(page)
  // The sample comes with a week filled in (the owner, Dec 23): one unit, three people in each shop area.
  await expect(s.getByTestId('simple-question')).toHaveText('Can my crew build 1 unit this week?')
  await expect(s.getByTestId('simple-demand')).toHaveValue('1')
  await expect(s.getByTestId('simple-people')).toHaveValue('3')
  await expect(s.getByTestId('sample-note')).toContainText('Sample: a 500-wire control cabinet.')
  await expect(s.getByTestId('sample-note')).toContainText('Its week is made up too: 1 unit and 3 people in each shop area.')
  await expect(s.getByTestId('simple-start-own')).toHaveText('Start my own wire list')
  const value = await answerFor(page, '1')
  // The sample carries its own method, point-to-point, though this site set formboard (the owner, Dec 23), and its own
  // crew, experienced (Jan 1, 2027): its week has units to spare at the Panel area, its one shop area (0.78 units a
  // week in the 2026 plan year, as the backend test pins; the screen takes the current year).
  await expect(s.getByTestId('simple-verdict')).toContainText(/^Yes: [\d.]+ units? a week to spare\./)
  await expect(s.getByTestId('simple-condition')).toContainText('With 3 people in each shop area, Engineering at its setting')
  await expect(s.getByTestId('simple-areas').locator('[data-area="Panel area"]')).toHaveClass(/limit/)
  await expect(s.getByTestId('simple-areas').locator('[data-area="Formboard area"]')).toHaveCount(0)

  await openHow(s)
  await expect(s.getByTestId('simple-uses').locator('[data-use="engineering"]')).toHaveText('1')
  await expect(s.getByTestId('simple-uses').locator('[data-use="product"]')).toHaveText('Standard panel · Point-to-point wiring (the sample\'s own)')
  await expect(s.getByTestId('simple-uses').locator('[data-use="crew"]')).toHaveText('Experienced (the sample\'s own)')
  await expect(s.getByTestId('simple-how')).toContainText('Units per week, limiting area = smaller of')
  await s.getByTestId('simple-open-planner').click()
  await expect(page.getByRole('tab', { name: 'Calculate', exact: true })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByTestId('run-form')).toBeVisible()
  // The planner holds the sample with its week typed in, on the sample's own method, and says so.
  await expect(page.getByLabel('Demand, units a week')).toHaveValue('1')
  await expect(page.getByLabel('People, Panel area')).toHaveValue('3')
  await expect(page.getByLabel('People, Engineering')).toHaveValue('')
  await expect(page.getByLabel('People, Formboard area')).toHaveCount(0)
  await expect(page.getByLabel('Crew')).toHaveValue('')
  await expect(page.getByLabel('Crew').locator('option:checked')).toHaveText('The sample\'s own (Experienced)')
  await expect(page.getByTestId('sample-note')).toContainText('Sample: a 500-wire control cabinet.')
  await expect(page.getByTestId('differences')).toContainText('the sample\'s own, this run only')
  await expect(page.getByTestId('answer-second')).toContainText('for 1 unit a week.')
  await expect(page.getByTestId('answer-value')).toHaveText(value)
})

test('for other orders too, the simple screen and the planner it fills show the same answer', async ({ page }) => {
  await setMethod(page)
  await page.goto('/')
  const s = screen(page)
  for (const [demand, people] of [['2', '3'], ['40', '1'], ['3', '12']] as const) {
    await page.getByRole('tab', { name: 'This week' }).click()
    await s.getByTestId('simple-demand').fill(demand)
    await s.getByTestId('simple-people').fill(people)
    await expect(s.getByTestId('simple-question')).toHaveText(`Can my crew build ${demand} units this week?`)
    const value = await answerFor(page, demand)
    await expect(s.getByTestId('simple-verdict')).toContainText(/^(Yes: [\d.]+ units? a week to spare\.|No: [\d.]+ units? a week short\.)/)
    await openHow(s)
    await s.getByTestId('simple-open-planner').click()
    await expect(page.getByTestId('run-form')).toBeVisible()
    // The planner holds the same order: the list, the demand, the people in each shop area, Engineering left blank.
    await expect(page.getByLabel('Demand, units a week')).toHaveValue(demand)
    await expect(page.getByLabel('People, Formboard area')).toHaveValue(people)
    await expect(page.getByLabel('People, Panel area')).toHaveValue(people)
    await expect(page.getByLabel('People, Engineering')).toHaveValue('')
    await expect(page.getByTestId('answer-second')).toContainText(`for ${demand} units a week.`)
    await expect(page.getByTestId('answer-value')).toHaveText(value)
  }
  // Back on This week, the order is still there.
  await page.getByRole('tab', { name: 'This week' }).click()
  await expect(s.getByTestId('simple-demand')).toHaveValue('3')
})

test('a person\'s own wire list starts empty and asks for the list; the sample comes back with one press', async ({ page }) => {
  await setMethod(page)
  await page.goto('/')
  const s = screen(page)
  await expect(s.getByTestId('answer-value')).toBeVisible()
  await s.getByTestId('simple-start-own').click()
  await expect(s.getByTestId('simple-wire-list')).toHaveAttribute('data-rows', '0')
  // The focus goes to the grid's first cell, as it went to the text box the grid replaced.
  await expect(s.getByTestId('simple-wire-list').locator('[role="gridcell"]:focus')).toHaveCount(1)
  await expect(s.getByTestId('answer-empty')).toHaveText('Paste a wire list to see the units a week')
  await expect(s.getByTestId('sample-note')).toHaveText('The system is configurable to be adapted to your custom requirements and shop conditions.')
  await s.getByTestId('simple-sample-back').click()
  await expect(s.getByTestId('sample-note')).toContainText('Sample: a 500-wire control cabinet.')
  await expect(s.getByTestId('simple-demand')).toHaveValue('1')
  await expect(s.getByTestId('simple-people')).toHaveValue('3')
  await expect(s.getByTestId('answer-value')).toBeVisible()
})

test('in Spanish the simple screen asks and answers in shop-floor words, as usted', async ({ page }) => {
  await setMethod(page)
  await page.addInitScript(() => localStorage.setItem('language', 'es'))
  await page.goto('/')
  await expect(page.getByRole('tab', { name: 'Esta semana' })).toHaveAttribute('aria-selected', 'true')
  const s = screen(page)
  await expect(s.getByTestId('simple-question')).toHaveText('¿Puede mi cuadrilla armar 1 unidad esta semana?')
  await expect(s.getByTestId('sample-note')).toContainText('Su semana también es inventada: 1 unidad y 3 personas en cada área del taller.')
  await expect(s.getByText('Personas en cada área del taller', { exact: true })).toBeVisible()
  await expect(s.getByText('Unidades esta semana', { exact: true })).toBeVisible()
  await s.getByTestId('simple-demand').fill('2')
  await s.getByTestId('simple-people').fill('3')
  await expect(s.getByTestId('simple-question')).toHaveText('¿Puede mi cuadrilla armar 2 unidades esta semana?')
  await expect(s.getByTestId('answer-second')).toContainText('para 2 unidades por semana.')
  await expect(s.getByTestId('simple-verdict')).toContainText(/^No: faltan [\d.]+ unidades por semana\./)
  await expect(s.getByTestId('simple-condition')).toContainText('Con 3 personas en cada área del taller, Ingeniería con su ajuste')
  await openHow(s)
  await expect(s.getByTestId('simple-how-toggle')).toHaveText('Ocultar cómo se calcula')
  await expect(s.getByTestId('simple-open-planner')).toContainText('Abrir el planeador completo')
})

test('a Reader sees the reader note and a way to saved results, not a form', async ({ page }) => {
  // A Reader account, as team mode signs one in; the server stays in solo mode, so the other tests are not touched.
  await page.route('**/api/me', route => route.fulfill({ json: { mode: 'team', signed_in: true, name: 'reader1', role: 'Reader', configurator: false, can_run: false, can_manage: false, app_version: 'test' } }))
  let previews = 0
  page.on('request', (request) => {
    if (request.url().includes('/api/preview'))
      previews += 1
  })
  await page.goto('/')
  const s = screen(page)
  await expect(s.getByTestId('simple-reader')).toContainText('Your account reads saved results.')
  await expect(s.getByTestId('simple-inputs')).toHaveCount(0)
  await expect(page.getByRole('tab', { name: 'Calculate', exact: true })).toHaveCount(0)
  await s.getByTestId('simple-open-saved').click()
  await expect(page.getByRole('tab', { name: 'Saved results' })).toHaveAttribute('aria-selected', 'true')
  expect(previews).toBe(0)
})

// On a failure, name the elements that reach past the screen's edge, so the cause is in the report.
async function overflowing(page: Page) {
  return page.evaluate(() => {
    const width = document.documentElement.clientWidth
    const over = document.documentElement.scrollWidth - width
    // A table inside its own scroll box scrolls in that box, by design (the wire-list grid); the page itself does not.
    const inScrollBox = (el: Element) => {
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        if (['auto', 'scroll'].includes(getComputedStyle(p).overflowX))
          return true
      }
      return false
    }
    const wide = [...document.querySelectorAll('body *')]
      // The toast list waits off the screen's edge until a toast shows; it never widens the page.
      .filter(el => !el.closest('[data-sonner-toaster]') && el.getBoundingClientRect().width > 0 && el.getBoundingClientRect().right > width + 0.5 && !inScrollBox(el))
      .map(el => `${el.tagName.toLowerCase()}.${String((el as HTMLElement).className).slice(0, 40)}[${el.textContent?.trim().slice(0, 20)}]`)
    return { over, wide }
  })
}

// Every tap target on the simple screen at least 44 px each way, and no text under 14 px.
async function smallThings(page: Page) {
  return page.evaluate(() => {
    const root = document.querySelector('[data-testid="simple-screen"]')!
    const shown = (el: Element) => (el as HTMLElement).offsetParent !== null || getComputedStyle(el).position === 'fixed'
    const targets = [...root.querySelectorAll('button, select, input:not(.sr-only), textarea, summary, label.obtn')]
      .filter(el => shown(el) && !el.closest('.slim'))
      .filter((el) => {
        const box = el.getBoundingClientRect()
        return box.height < 44 || box.width < 44
      })
      .map(el => `${el.tagName.toLowerCase()}[${el.getAttribute('data-testid') ?? el.textContent?.trim().slice(0, 30)}]`)
    const text = [...root.querySelectorAll('*')]
      .filter(el => shown(el) && [...el.childNodes].some(n => n.nodeType === Node.TEXT_NODE && n.textContent!.trim()))
      .filter(el => Number.parseFloat(getComputedStyle(el).fontSize) < 14)
      .map(el => `${el.tagName.toLowerCase()}[${el.textContent?.trim().slice(0, 30)}]`)
    return { targets, text }
  })
}

test.describe('at 360 px wide', () => {
  test.use({ viewport: { width: 360, height: 800 } })

  for (const language of ['en', 'es'] as const) {
    test(`the simple screen fits with nothing cut off, its taps and text big enough, in ${language}`, async ({ page }) => {
      await setMethod(page)
      await page.addInitScript(l => localStorage.setItem('language', l), language)
      await page.goto('/')
      const s = screen(page)
      await s.getByTestId('simple-demand').fill('2')
      await s.getByTestId('simple-people').fill('3')
      await expect(s.getByTestId('simple-verdict')).toBeVisible()
      expect(await overflowing(page)).toEqual({ over: 0, wide: [] })
      await openHow(s)
      await expect(s.getByTestId('simple-open-planner')).toBeVisible()
      expect(await overflowing(page)).toEqual({ over: 0, wide: [] })
      expect(await smallThings(page)).toEqual({ targets: [], text: [] })
    })
  }
})

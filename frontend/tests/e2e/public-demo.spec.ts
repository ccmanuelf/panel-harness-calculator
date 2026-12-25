import type { Browser, Page } from '@playwright/test'
import { expect, test } from '@playwright/test'

// The public demo (CALCULATOR_DEMO=1, SPEC D37 and AC26) through its real wiring: the page, the API and the SQLite
// file of a second backend that playwright.config.ts starts with the demo on, on a port and a database of its own.
// Each browser context is its own visitor, by the cookie the demo sets; nothing here saves a setting.

async function visitor(browser: Browser, language: 'en' | 'es' = 'en') {
  const context = await browser.newContext()
  const page = await context.newPage()
  await page.addInitScript(lang => localStorage.setItem('language', lang), language)
  await page.goto('/')
  return { context, page }
}

async function savedRows(page: Page) {
  await page.getByRole('tab', { name: 'Saved results' }).click()
  return page.getByTestId('saved-list').locator('tbody tr')
}

test('two visitors: A saves a run, and B does not see it in Saved results', async ({ browser }) => {
  const a = await visitor(browser)
  const b = await visitor(browser)
  try {
    // A runs the sample on the full planner and saves it.
    await a.page.getByRole('tab', { name: 'Calculate', exact: true }).click()
    await expect(a.page.getByTestId('run-form')).toBeVisible()
    await expect(a.page.getByTestId('start-own')).toBeVisible() // a new visitor opens on the sample
    await expect(a.page.getByTestId('answer-value')).toBeVisible()
    const save = a.page.getByTestId('save')
    await save.click()
    await expect(save).toHaveText('Saved')

    const mine = await savedRows(a.page)
    await expect(mine).toHaveCount(1)
    await expect(mine.first()).toContainText('Run on the public demo')

    // B, another browser, has its own empty list and opens on the sample too.
    await b.page.getByRole('tab', { name: 'Saved results' }).click()
    await expect(b.page.getByText('No saved results yet.')).toBeVisible()
    await expect(b.page.getByTestId('saved-list')).toHaveCount(0)
    await b.page.getByRole('tab', { name: 'Calculate', exact: true }).click()
    await expect(b.page.getByTestId('start-own')).toBeVisible()

    // A still sees its own run after B looked.
    await a.page.reload()
    await expect(await savedRows(a.page)).toHaveCount(1)
  }
  finally {
    await a.context.close()
    await b.context.close()
  }
})

test('the demo line and its second line show above every screen, with no Accounts tab and Settings that cannot be saved', async ({ browser }) => {
  const { context, page } = await visitor(browser)
  try {
    const line = page.getByTestId('demo-line')
    const second = page.getByTestId('demo-line-2')
    await expect(page.getByTestId('who')).toHaveText(/^Visitor, /)
    for (const tab of ['This week', 'Calculate', 'Saved results', 'Settings', 'Guide']) {
      await page.getByRole('tab', { name: tab, exact: true }).click()
      await expect(line).toHaveText('Public demo: nothing is kept. Run and export as many times as you like.')
      await expect(line).toBeVisible()
      await expect(second).toHaveText('What you type goes to this demo\'s server; other visitors don\'t see it.')
      await expect(second).toBeVisible()
    }
    await expect(page.getByRole('tab', { name: 'Accounts' })).toHaveCount(0)

    await page.getByRole('tab', { name: 'Settings', exact: true }).click()
    await expect(page.getByTestId('settings-editable')).toHaveText('On the public demo the settings are not saved: change a value for your own run only, under Changes for this run only on Calculate.')
    // A PowerUser sees every setting, but no setting offers Edit, so none can be saved.
    await expect(page.getByTestId('setting-rates')).toBeVisible()
    await expect(page.getByRole('button', { name: /^Edit / })).toHaveCount(0)
  }
  finally {
    await context.close()
  }
})

test('on the Spanish page both demo lines read in Spanish', async ({ browser }) => {
  const { context, page } = await visitor(browser, 'es')
  try {
    await expect(page.getByTestId('demo-line')).toHaveText('Demostración pública: no se guarda nada. Calcule y exporte cuantas veces quiera.')
    await expect(page.getByTestId('demo-line-2')).toHaveText('Lo que escriba se envía al servidor de esta demostración; otros visitantes no lo ven.')
    await expect(page.getByTestId('who')).toHaveText(/^Visitante, /)
    await expect(page.getByRole('tab', { name: 'Cuentas' })).toHaveCount(0)
  }
  finally {
    await context.close()
  }
})

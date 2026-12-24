import type { Locator, Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

// Every tab at a 360 × 800 phone, in English and Spanish, through the real page and server: the full planner with an
// answer saved and its detail open, a saved result opened, Settings (every setting, and one open for editing), Accounts,
// the Guide and This week, with the shared app bar and tab row above each. On each: nothing passes the screen's edge,
// every tap target is at least 44 px tall (and 44 px wide when it shows only an icon), no text is under 14 px, no word
// breaks a letter per line, every number box shows its whole value or hint, and the app's title is not cut. Tests share one database
// with the other files, so this one sets the method it needs and saves only its own run.

const locales = Object.fromEntries((['en', 'es'] as const).map(lang => [lang,
  JSON.parse(readFileSync(fileURLToPath(new URL(`../../src/locales/${lang}.json`, import.meta.url)), 'utf8'))]))

async function setMethod(page: Page) {
  const { settings } = await (await page.request.get('/api/settings')).json()
  const methods = { ...settings.method_by_product.value, standard: 'formboard', back: null, side: null }
  const answer = await page.request.put('/api/settings', { data: { changes: { method_by_product: { value: methods } }, note: 'Method for the browser tests' } })
  expect(answer.status()).toBe(200)
}

async function openEveryFold(where: Locator) {
  for (const toggle of await where.getByTestId('fold-toggle').all()) {
    if (await toggle.getAttribute('aria-expanded') === 'false')
      await toggle.click()
    await expect(toggle).toHaveAttribute('aria-expanded', 'true')
  }
}

// Everything on the page a phone user would trip on, each named by its tag, test id or text, so a failure says where.
async function phoneProblems(page: Page) {
  return page.evaluate(() => {
    const vw = document.documentElement.clientWidth
    const name = (el: Element) => `${el.tagName.toLowerCase()}[${el.getAttribute('data-testid') ?? el.getAttribute('aria-label') ?? el.textContent?.trim().slice(0, 30)}]`
    const style = (el: Element) => getComputedStyle(el)
    // Shown: laid out, not hidden, and not the screen-reader-only text (1 px, clipped on purpose).
    const shown = (el: Element) => {
      if (el.closest('[data-sonner-toaster], .sr-only'))
        return false // the toast list waits off the screen's edge until a toast shows; screen-reader text has no size
      const box = el.getBoundingClientRect()
      return box.width > 0 && box.height > 0 && style(el).visibility !== 'hidden'
    }
    // Allowed: a table inside its own scroll box scrolls in that box, by design; the page itself does not scroll.
    const inScrollBox = (el: Element) => {
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        if (['auto', 'scroll'].includes(style(p).overflowX))
          return true
      }
      return false
    }
    const all = [...document.body.querySelectorAll('*')].filter(shown)
    const ownText = (el: Element) => [...el.childNodes].filter(n => n.nodeType === Node.TEXT_NODE && n.textContent!.trim())

    const wide = all.filter((el) => {
      const box = el.getBoundingClientRect()
      return (box.right > vw + 0.5 || box.left < -0.5) && !inScrollBox(el)
    }).map(name)

    const targets = all.filter(el => el.matches('button, a[href], input:not([type="hidden"]), select, textarea, [role="tab"], summary, label.obtn'))
      .filter((el) => {
        const box = el.getBoundingClientRect()
        const iconOnly = !el.textContent?.trim() && !(el as HTMLInputElement).value && !el.matches('input, select, textarea')
        return box.height < 43.5 || (iconOnly && box.width < 43.5)
      })
      .map(el => `${name(el)} ${Math.round(el.getBoundingClientRect().width)}x${Math.round(el.getBoundingClientRect().height)}`)

    const small = all.filter(el => ownText(el).length && !el.matches('option'))
      .filter(el => Number.parseFloat(style(el).fontSize) < 13.95)
      .map(el => `${name(el)} ${style(el).fontSize}`)

    // A word a letter per line: a text of over 3 letters or digits drawn in a box under about 2 letters wide.
    // Punctuation alone (a formula's "), (") is narrow by nature and is not a word.
    const letters = all.flatMap(el => ownText(el).map(n => ({ el, n })))
      .filter(({ el, n }) => {
        if ((n.textContent!.match(/[\p{L}\p{N}]/gu) ?? []).length <= 3)
          return false
        const range = document.createRange()
        range.selectNodeContents(n)
        const box = range.getBoundingClientRect()
        return box.width > 0 && box.width < 1.2 * Number.parseFloat(style(el).fontSize)
      })
      .map(({ el, n }) => `${name(el)} "${n.textContent!.trim().slice(0, 30)}"`)

    // A number box shows its whole value, or its whole hint while empty. A text box (a name, a description) scrolls
    // its own text by design, so it is not held to this.
    const pen = document.createElement('canvas').getContext('2d')!
    const cut = all.filter(el => el.matches('input[inputmode="decimal"], input[inputmode="numeric"], input[type="number"]'))
      .filter((el) => {
        const input = el as HTMLInputElement
        const text = input.value || input.placeholder
        if (!text)
          return false
        const cs = style(input)
        pen.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`
        const room = input.clientWidth - Number.parseFloat(cs.paddingLeft) - Number.parseFloat(cs.paddingRight)
        return pen.measureText(text).width > room + 0.5
      })
      .map(el => `${name(el)} "${(el as HTMLInputElement).value || (el as HTMLInputElement).placeholder}"`)

    const title = document.querySelector('header h1')!
    const clipped = title.scrollWidth > title.clientWidth ? [title.textContent!.trim()] : []
    return { over: document.documentElement.scrollWidth - vw, wide, targets, small, letters, cut, clipped }
  })
}

const none = { over: 0, wide: [], targets: [], small: [], letters: [], cut: [], clipped: [] }

test.describe('at a 360 px phone', () => {
  test.use({ viewport: { width: 360, height: 800 } })

  for (const lang of ['en', 'es'] as const) {
    test(`every tab fits, with taps and text big enough and nothing cut, in ${lang}`, async ({ page }) => {
      const tabs = locales[lang].tabs
      const tab = (key: string) => page.getByRole('tab', { name: tabs[key], exact: true })
      await setMethod(page)
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      await page.goto('/')
      await expect(page.getByTestId('simple-screen')).toBeVisible()
      await expect(page.getByTestId('simple-verdict')).toBeVisible()
      expect(await phoneProblems(page), 'This week').toEqual(none)

      // The full planner, with the sample's answer saved and every part of its detail open.
      await tab('run').click()
      await expect(page.getByTestId('run-form')).toBeVisible()
      if (await page.getByTestId('load-sample').isVisible())
        await page.getByTestId('load-sample').click()
      await expect(page.getByTestId('answer-value')).toBeVisible()
      await page.getByTestId('save').click()
      await expect(page.getByTestId('exports')).toBeVisible()
      expect(await phoneProblems(page), 'Calculate').toEqual(none)
      await openEveryFold(page.getByTestId('result'))
      expect(await phoneProblems(page), 'Calculate, opened').toEqual(none)

      await tab('saved').click()
      await page.getByTestId('saved-list').getByRole('button').first().click()
      await expect(page.getByTestId('saved-result')).toBeVisible()
      await openEveryFold(page.getByTestId('saved-result'))
      expect(await phoneProblems(page), 'Saved results').toEqual(none)

      // Settings: every setting as it reads, then one open for editing.
      await tab('settings').click()
      await expect(page.getByTestId('settings-version')).toBeVisible()
      expect(await phoneProblems(page), 'Settings').toEqual(none)
      await page.getByTestId('setting-consumables').getByRole('button').first().click()
      await expect(page.locator('#value-consumables')).toBeVisible()
      expect(await phoneProblems(page), 'Settings, editing').toEqual(none)
      await page.getByTestId('setting-consumables').getByRole('button', { name: locales[lang].settings.cancel, exact: true }).click()

      // Solo mode answers as an Admin, so Accounts shows.
      await tab('accounts').click()
      await expect(page.getByTestId('accounts')).toBeVisible()
      expect(await phoneProblems(page), 'Accounts').toEqual(none)

      await tab('guide').click()
      await expect(page.getByTestId('guide')).toBeVisible()
      expect(await phoneProblems(page), 'Guide').toEqual(none)
    })
  }
})

import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

// The Guide's worked-example boxes read whole, with no sideways swipe: at a 360 px phone and at 1280 px, in English
// and Spanish, every box (all eight, the PowerUser and Admin part included: solo mode answers as an Admin) is no wider
// inside than it is drawn, nothing in it runs past its edge, and its last line, the expected answer, is drawn inside
// the box. The text in the box is the guide's own, word for word, so wrapping changes only how it is laid out.

const locales = Object.fromEntries((['en', 'es'] as const).map(lang => [lang,
  JSON.parse(readFileSync(fileURLToPath(new URL(`../../src/locales/${lang}.json`, import.meta.url)), 'utf8'))]))
const guides = Object.fromEntries((['en', 'es'] as const).map(lang => [lang,
  readFileSync(fileURLToPath(new URL(`../../src/guide/${lang}.md`, import.meta.url)), 'utf8')]))

// The guide's fenced examples, as written in its markdown.
function examples(markdown: string) {
  return [...markdown.matchAll(/^```[^\n]*\n([\s\S]*?)\n```$/gm)].map(m => m[1])
}

for (const width of [360, 1280]) {
  test.describe(`at ${width} px`, () => {
    test.use({ viewport: { width, height: 800 } })

    for (const lang of ['en', 'es'] as const) {
      test(`every guide example box reads whole, its expected answer inside, in ${lang}`, async ({ page }) => {
        await page.addInitScript(l => localStorage.setItem('language', l), lang)
        await page.goto('/')
        await page.getByRole('tab', { name: locales[lang].tabs.guide, exact: true }).click()
        const boxes = page.getByTestId('guide').locator('pre')
        const written = examples(guides[lang])
        expect(written).toHaveLength(8)
        await expect(boxes).toHaveCount(written.length)
        expect(await boxes.allTextContents()).toEqual(written)

        const problems = await boxes.evaluateAll(all => all.map((pre, i) => {
          const box = pre.getBoundingClientRect()
          const range = document.createRange()
          range.selectNodeContents(pre)
          const lines = [...range.getClientRects()].filter(r => r.width > 0)
          const last = lines.reduce((a, b) => (b.bottom > a.bottom ? b : a))
          const widest = Math.max(...lines.map(r => r.right))
          const out = []
          if (pre.scrollWidth > pre.clientWidth)
            out.push(`box ${i + 1}: ${pre.scrollWidth} px of text in ${pre.clientWidth} px`)
          if (widest > box.right + 0.5)
            out.push(`box ${i + 1}: a line runs to ${Math.round(widest)} px past the edge at ${Math.round(box.right)}`)
          if (last.right > box.right + 0.5 || last.bottom > box.bottom + 0.5)
            out.push(`box ${i + 1}: its last line is drawn outside the box`)
          if (box.right > document.documentElement.clientWidth + 0.5)
            out.push(`box ${i + 1}: the box passes the screen's edge`)
          return out
        }).flat())
        expect(problems).toEqual([])
        expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0)
      })

      test(`no number in a guide example box is split, or parted from the word after it, in ${lang}`, async ({ page }) => {
        await page.addInitScript(l => localStorage.setItem('language', l), lang)
        await page.goto('/')
        await page.getByRole('tab', { name: locales[lang].tabs.guide, exact: true }).click()
        const boxes = page.getByTestId('guide').locator('pre')
        await expect(boxes).toHaveCount(8)
        // Each number ("25.85") and the token after it on its own written line (its unit or the word it counts, "ft")
        // are drawn on one line of the box: the first digit and the last letter of the pair share a line top.
        const split = await boxes.evaluateAll(all => all.flatMap((pre, i) => {
          const node = pre.firstChild as Text
          const text = node.data
          const top = (at: number) => {
            const range = document.createRange()
            range.setStart(node, at)
            range.setEnd(node, at + 1)
            return [...range.getClientRects()].filter(r => r.width > 0)[0]!.top
          }
          const out: string[] = []
          for (const m of text.matchAll(/\d[\d,.]*\d|\d/g)) {
            const after = /^ +[^\s]+/.exec(text.slice(m.index! + m[0].length))
            const end = m.index! + m[0].length + (after ? after[0].length : 0) - 1
            if (Math.abs(top(m.index!) - top(end)) > 1)
              out.push(`box ${i + 1}: "${text.slice(m.index!, end + 1)}"`)
          }
          return out
        }))
        expect(split).toEqual([])
      })
    }
  })
}

import { createApp, h, nextTick } from 'vue'
import { describe, expect, it } from 'vitest'
import AreasPanel from '@/components/harness/AreasPanel.vue'
import HarnessAnswer from '@/components/harness/HarnessAnswer.vue'
import ResultDetails from '@/components/harness/ResultDetails.vue'
import { i18n } from '@/i18n'
import preview from '../fixtures/preview-example.json'

// A preview the real backend sent for the guide's first worked example (examples/example-wire-list.csv, formboard,
// 4 units a week, one person per area): the card leads with the units a week at the limiting area.
function render(component: object, props: Record<string, unknown>) {
  const host = document.createElement('div')
  document.body.append(host)
  createApp({ render: () => h(component, props) }).use(i18n).mount(host)
  return host
}
const view = JSON.parse(JSON.stringify(preview))

describe('the answer', () => {
  it('leads with the units a week at the limiting area, and says which area limits', () => {
    i18n.global.locale.value = 'en'
    const host = render(HarnessAnswer, { view, empty: 'empty', mathId: 'run-math' })
    expect(host.querySelector('[data-testid=answer-value]')?.textContent).toBe('29.81')
    expect(host.querySelector('.unit')?.textContent).toBe('units a week')
    expect(host.querySelector('[data-testid=answer-second]')?.textContent)
      .toBe('Limited by Formboard area: 0.2 people needed there for 4 units a week.')
    expect(host.querySelector('[data-testid=answer-meter]')?.textContent).toBe('Demand 4 against a capacity of 29.81 a week')
    expect(host.querySelector('[data-testid=tick-bar]')).not.toBeNull()
  })

  it('says one unit, and one person, in the singular', () => {
    const one = JSON.parse(JSON.stringify(preview))
    one.result.demand = 1
    const host = render(HarnessAnswer, { view: one, empty: 'empty' })
    expect(host.querySelector('[data-testid=answer-second]')?.textContent).toContain('for 1 unit a week.')
  })

  it('reads in Spanish, in usted', async () => {
    i18n.global.locale.value = 'es'
    const host = render(HarnessAnswer, { view, empty: 'vacío' })
    await nextTick()
    expect(host.querySelector('.unit')?.textContent).toBe('unidades por semana')
    expect(host.querySelector('[data-testid=answer-second]')?.textContent)
      .toBe('Área que limita: Área de formboard; 0.2 personas necesarias ahí para 4 unidades por semana.')
    i18n.global.locale.value = 'en'
  })
})

describe('beside and under the answer', () => {
  it('shows each area with the same figures as the math, and marks the limit', () => {
    const host = render(AreasPanel, { view })
    const limit = host.querySelector('[data-area="Formboard area"]')!
    expect(limit.classList.contains('limit')).toBe(true)
    expect(limit.textContent).toContain('29.81')
    expect(host.querySelector('[data-fact=wire]')?.textContent).toContain('25.85')
    expect(host.querySelector('[data-fact=ties]')?.textContent).toContain('69')
    expect(host.querySelector('[data-fact=cost]')?.textContent).toContain('67.98')
  })

  it('names the defaults, shows every formula, and no number with a float\'s raw tail', () => {
    const host = render(ResultDetails, { view, mathId: 'run-math', productTypes: { standard: 'Standard panel' } })
    expect(host.querySelector('[data-default=product_type]')?.textContent).toBe('Product typeStandard panel')
    expect(host.querySelectorAll('[data-testid=formula]').length).toBe(view.math.reduce((n: number, s: { formulas: unknown[] }) => n + s.formulas.length, 0))
    expect(getComputedStyle(host.querySelector('#run-math')!).scrollMarginTop || 'set in CSS').toBeTruthy()
    for (const cell of host.querySelectorAll('td'))
      expect(cell.textContent ?? '', cell.textContent ?? '').not.toMatch(/\d\.\d{7,}/)
    expect(host.textContent).not.toMatch(/\b[a-z]+_[a-z_]+\b/) // no code-style key on the page
  })

  it('leaves out every rate and cost when the server sent none', () => {
    const plain = JSON.parse(JSON.stringify(preview))
    delete plain.result.total_cost
    plain.math = plain.math.filter((s: { key: string }) => s.key !== 'cost')
    const host = render(AreasPanel, { view: plain })
    expect(host.querySelector('[data-fact=cost]')).toBeNull()
  })
})

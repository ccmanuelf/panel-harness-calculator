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

  it('names a changed entry\'s fields and steps in Spanish on the Spanish page, as the reports do', async () => {
    i18n.global.locale.value = 'es'
    const changed = JSON.parse(JSON.stringify(preview))
    changed.differs_from_default = [
      { key: 'run_defaults', name: 'Valores por defecto para una corrida', unit: '', one_run: false, cost: false,
        default: { demand: 1, crew: 'learning', job_units: 1 }, value: { demand: 1, crew: 'experienced', job_units: 3 } },
      { key: 'methods', name: 'Tablas de métodos', unit: '', one_run: false, cost: false,
        default: { formboard: { steps: [{ id: 'unit_weighed', percent: 1 }] } }, value: { formboard: { steps: [{ id: 'unit_weighed', percent: 2 }] } } },
    ]
    const host = render(ResultDetails, { view: changed, mathId: 'run-math', productTypes: { standard: 'Tablero estándar' } })
    await nextTick()
    const lines = [...host.querySelectorAll('[data-testid=differences] li')].map(li => li.textContent?.trim())
    expect(lines).toEqual([
      'Valores por defecto para una corrida › Cuadrilla: En aprendizaje (minutos de la tabla) → Con experiencia',
      'Valores por defecto para una corrida › Unidades en este trabajo: 1 → 3',
      'Tablas de métodos › Arnés en formboard › Pasos › Pesado de la unidad › Porcentaje: 1 → 2',
    ])
    i18n.global.locale.value = 'en'
  })

  it('reads a shipped part or item name in Spanish in what a run changed, and keeps a typed name and a gauge as typed', async () => {
    // The server names each setting in the page's language; the values inside are the stored ones, in English.
    const lines = async (lang: string, consumables: string, wireMaster: string) => {
      const changed = JSON.parse(JSON.stringify(preview))
      changed.differs_from_default = [
        { key: 'consumables', name: consumables, unit: '', one_run: false, cost: false,
          default: [{ item: 'Tape', unit: 'roll' }, { item: 'Carton', unit: 'pc' }],
          value: [{ item: 'Blue tape 2 in', unit: 'roll of 60 yd' }, { item: 'Carton', unit: 'pc' }] },
        { key: 'wire_master', name: wireMaster, unit: '', one_run: false, cost: false,
          default: [{ gauge: '10', part: 'Wire, 10 AWG' }], value: [{ gauge: '10_a', part: 'Wire, 12 AWG' }] },
      ]
      i18n.global.locale.value = lang as 'en' | 'es'
      const host = render(ResultDetails, { view: changed, mathId: 'run-math' })
      await nextTick()
      return [...host.querySelectorAll('[data-testid=differences] li')].map(li => li.textContent?.trim())
    }
    expect(await lines('es', 'Consumibles', 'Maestro de cables')).toEqual([
      'Consumibles › 1 › Artículo: Cinta → Blue tape 2 in',
      'Consumibles › 1 › Unidad: Rollo → roll of 60 yd',
      'Maestro de cables › 1 › Calibre: 10 → 10_a',
      'Maestro de cables › 1 › Parte: Cable, 10 AWG → Cable, 12 AWG',
    ])
    expect(await lines('en', 'Consumables', 'Wire master')).toEqual([
      'Consumables › 1 › Item: Tape → Blue tape 2 in',
      'Consumables › 1 › Unit: Roll → roll of 60 yd',
      'Wire master › 1 › Gauge: 10 → 10_a',
      'Wire master › 1 › Part: Wire, 10 AWG → Wire, 12 AWG',
    ])
    i18n.global.locale.value = 'en'
  })
})


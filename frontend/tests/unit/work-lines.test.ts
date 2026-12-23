import { createApp, h, nextTick } from 'vue'
import { afterEach, describe, expect, it } from 'vitest'
import ResultDetails from '@/components/harness/ResultDetails.vue'
import { i18n, language } from '@/i18n'
import preview from '../fixtures/preview-example.json'

// The work lines table: a percent line (Visual inspection, Unit weighed, Visual inspection, mounting) says what it is
// counted by as the reports print it, "% of {stages}" ("% de {etapas}"), in the page's language, never the key
// "Percent". The preview is the guide's first worked example as the real backend sent it.
describe('the work lines table', () => {
  afterEach(() => {
    i18n.global.locale.value = 'en'
    language.value = 'en'
  })

  async function countedBy(lang: 'en' | 'es') {
    i18n.global.locale.value = lang
    language.value = lang
    const host = document.createElement('div')
    document.body.append(host)
    createApp({ render: () => h(ResultDetails, { view: JSON.parse(JSON.stringify(preview)), mathId: 'run-math' }) }).use(i18n).mount(host)
    await nextTick()
    const cell = (step: string) => host.querySelector(`[data-testid=lines] [data-step="${step}"]`)!.querySelectorAll('td')[3]!.textContent
    return { host, cell }
  }

  it('names the stages a percent line is a share of, in English', async () => {
    const { cell } = await countedBy('en')
    expect(cell('visual_inspection')).toBe('% of Assembly')
    expect(cell('unit_weighed')).toBe('% of Assembly')
    expect(cell('visual_inspection_mounting')).toBe('% of Assembly + Mounting')
    expect(cell('eng_jumpers')).toBe('Jumpers')
  })

  it('names them in Spanish on the Spanish page, with no "Percent" left', async () => {
    const { host, cell } = await countedBy('es')
    expect(cell('visual_inspection')).toBe('% de Ensamble')
    expect(cell('unit_weighed')).toBe('% de Ensamble')
    expect(cell('visual_inspection_mounting')).toBe('% de Ensamble + Montaje')
    expect(host.querySelector('[data-testid=lines]')!.textContent).not.toMatch(/Percent/)
  })
})

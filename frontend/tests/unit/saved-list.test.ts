import { createApp, h, nextTick } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { i18n, language } from '@/i18n'
import SavedScreen from '@/screens/SavedScreen.vue'

// The saved list reads the app's own words in the page's language: the sample's name, saved on either page, a blank
// name, and the solo user; a name or an account someone typed stays as typed.
describe('the saved list', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    i18n.global.locale.value = 'en'
    language.value = 'en'
  })

  const row = (id: number, name: string, created_by: string) => ({
    id, name, created_by, created_at: '2026-12-22T10:00:00+00:00', settings_version: 1, product_type: 'standard',
    mode: 'solo', limit_area: 'Formboard area', total_hours: 1.5, one_run_changes: false,
  })

  async function shown(lang: 'en' | 'es') {
    i18n.global.locale.value = lang
    language.value = lang
    const list = [row(3, 'Sample control cabinet', 'Solo user'), row(2, 'Gabinete de control de muestra', 'planner.2'),
      row(1, 'Line 4 cabinets', 'Solo user')]
    vi.stubGlobal('fetch', vi.fn().mockImplementation(async () => new Response(JSON.stringify(list), {
      status: 200,
      headers: { 'content-type': 'application/json' },
    })))
    const host = document.createElement('div')
    document.body.append(host)
    createApp({ render: () => h(SavedScreen) }).use(i18n).mount(host)
    for (let i = 0; i < 10 && !host.querySelector('[data-result="1"]'); i++)
      await new Promise(resolve => setTimeout(resolve, 10))
    await nextTick()
    return [3, 2, 1].map(id => [...host.querySelectorAll(`[data-result="${id}"] td`)].map(td => td.textContent?.trim()))
  }

  it('shows the sample\'s name and the solo user in Spanish on the Spanish page, whichever page saved it', async () => {
    const [sample, spanishSample, typed] = await shown('es')
    expect(sample).toContain('Gabinete de control de muestra')
    expect(sample).toContain('calculado en esta computadora')
    expect(spanishSample).toContain('Gabinete de control de muestra')
    expect(spanishSample).toContain('planner.2')
    expect(typed).toContain('Line 4 cabinets')
  })

  it('shows them in English on the English page', async () => {
    const [sample, spanishSample] = await shown('en')
    expect(sample).toContain('Sample control cabinet')
    expect(sample).toContain('Run on this computer')
    expect(spanishSample).toContain('Sample control cabinet')
  })
})

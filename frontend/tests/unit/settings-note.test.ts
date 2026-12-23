import type { SettingsAnswer } from '@/api'
import { createApp, h, nextTick } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { i18n, language } from '@/i18n'
import en from '@/locales/en.json'
import es from '@/locales/es.json'
import SettingsScreen from '@/screens/SettingsScreen.vue'

// A setting's edit box shows its shipped note in the page's language, as the setting reads above it. Left as shown,
// the save sends the shipped note as stored (English), so a save from the Spanish page does not turn it into a note
// of its own; a note the PowerUser or Admin types is saved as typed.
describe('a setting\'s edit box', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    i18n.global.locale.value = 'en'
    language.value = 'en'
  })

  const shipped = en.words.setting.run_defaults
  const answer = {
    version: { id: 1, created_at: '2026-12-23T10:00:00+00:00', created_by: 'seed file', note: '' },
    settings: { run_defaults: { name: shipped.name, unit: shipped.unit, note: shipped.note, source: 'default', value: { demand: 1 } } },
    differs_from_default: [],
    editable: true,
    source_tags: ['default', 'entered'],
    roles: [],
    current_year: 2026,
  } as unknown as SettingsAnswer

  async function opened(lang: 'en' | 'es') {
    i18n.global.locale.value = lang
    language.value = lang
    const sent: { changes: Record<string, { note?: string }> }[] = []
    vi.stubGlobal('fetch', vi.fn().mockImplementation(async (_url: string, init?: RequestInit) => {
      if (init?.method === 'PUT')
        sent.push(JSON.parse(String(init.body)))
      return new Response(JSON.stringify(init?.method === 'PUT' ? { version: 2 } : []), { status: 200, headers: { 'content-type': 'application/json' } })
    }))
    const host = document.createElement('div')
    document.body.append(host)
    createApp({ render: () => h(SettingsScreen, { answer }) }).use(i18n).mount(host)
    await nextTick()
    host.querySelector<HTMLButtonElement>('[data-testid=setting-run_defaults] button')!.click()
    await nextTick()
    const note = host.querySelector<HTMLInputElement>('#note-run_defaults')!
    const save = async () => {
      host.querySelector<HTMLButtonElement>('[data-testid=setting-run_defaults] .obtn.primary')!.click()
      for (let i = 0; i < 10 && !sent.length; i++)
        await new Promise(resolve => setTimeout(resolve, 10))
      return sent.at(-1)!.changes.run_defaults!.note
    }
    return { note, save }
  }

  // The language switch can change while the box is open: the box keeps the words it opened with.
  async function switched(to: 'en' | 'es') {
    i18n.global.locale.value = to
    language.value = to
    await nextTick()
  }

  it('shows the shipped note in Spanish on the Spanish page, and an unchanged save keeps it as shipped', async () => {
    const { note, save } = await opened('es')
    expect(note.value).toBe(es.words.setting.run_defaults.note)
    expect(await save()).toBe(shipped.note)
  })

  it('saves a note typed on the Spanish page as typed', async () => {
    const { note, save } = await opened('es')
    note.value = 'Nuestra propia nota.'
    note.dispatchEvent(new Event('input'))
    await nextTick()
    expect(await save()).toBe('Nuestra propia nota.')
  })

  it('shows and saves the shipped note in English on the English page', async () => {
    const { note, save } = await opened('en')
    expect(note.value).toBe(shipped.note)
    expect(await save()).toBe(shipped.note)
  })

  it('keeps the shipped note when the box was opened on the Spanish page and saved after switching to English', async () => {
    const { note, save } = await opened('es')
    await switched('en')
    expect(note.value).toBe(es.words.setting.run_defaults.note)
    expect(await save()).toBe(shipped.note)
  })

  it('keeps the shipped note when the box was opened on the English page and saved after switching to Spanish', async () => {
    const { note, save } = await opened('en')
    await switched('es')
    expect(note.value).toBe(shipped.note)
    expect(await save()).toBe(shipped.note)
  })
})

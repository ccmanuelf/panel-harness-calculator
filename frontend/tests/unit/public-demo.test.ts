import type { App as VueApp } from 'vue'
import { createApp, h, nextTick } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { i18n, language } from '@/i18n'
import { personName } from '@/lib/settingWords'
import App from '@/App.vue'
import RunScreen from '@/screens/RunScreen.vue'
import { me } from '@/session'
import enWords from '@/locales/en.json'
import esWords from '@/locales/es.json'
import seedFile from '../../../backend/app/seed/defaults.json'
import preview from '../fixtures/preview-example.json'

// The public demo (CALCULATOR_DEMO=1), as the page shows it: its line above every screen in the page's language, no
// Accounts tab (where the mode switch is), the settings read-only with the one-run line, and the method pick kept to
// this run. With the flag off the page is as before.

const seed = JSON.parse(JSON.stringify(seedFile.settings)) as Record<string, any>
const version = { id: 1, created_at: '2026-12-24T10:00:00+00:00', created_by: 'seed file', note: '' }
const mounted: VueApp[] = []
function mountInto(component: any, props: Record<string, unknown> = {}) {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(component, props) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  return host
}
const json = (body: unknown, status = 200, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', ...headers } })
// The wire-list grid's reading of the list (POST /api/wire-list): a one-row table.
const gridTable = { header: ['From', 'To', 'Gauge'], columns: { from_device: 0, to_device: 1, gauge: 2 }, rows: [['A1', 'B1', '14']], missing: ['qty', 'route_inside'], marks: [] }

function stubBackend(demo: boolean, role: 'PowerUser' | 'Admin') {
  const calls: { path: string, method: string, body?: any }[] = []
  vi.stubGlobal('fetch', vi.fn(async (path: string, init?: RequestInit) => {
    const p = String(path)
    calls.push({ path: p, method: init?.method ?? 'GET', body: init?.body ? JSON.parse(String(init.body)) : undefined })
    if (p.startsWith('/api/me'))
      return json({ mode: 'solo', signed_in: true, name: demo ? 'Public demo visitor' : 'Solo user', role, configurator: true, can_run: true, can_manage: role === 'Admin', demo, app_version: '1' })
    if (p.startsWith('/api/settings/versions'))
      return json([version])
    if (p.startsWith('/api/settings'))
      return json({ version, settings: seed, differs_from_default: [], editable: !demo, source_tags: [], roles: [], current_year: 2027 })
    if (p.startsWith('/api/last-inputs') || p.startsWith('/api/results'))
      return json(p.startsWith('/api/results') ? [] : {})
    if (p.startsWith('/api/wire-list'))
      return json(gridTable)
    return json(preview)
  }))
  return calls
}

async function mountApp(lang: 'en' | 'es') {
  i18n.global.locale.value = lang
  language.value = lang
  const host = mountInto(App)
  await vi.waitFor(() => expect(host.querySelector('[data-testid=who]')).not.toBeNull())
  await nextTick()
  return host
}

describe('the public demo on the page', () => {
  afterEach(() => {
    mounted.splice(0).forEach(app => app.unmount())
    vi.unstubAllGlobals()
    i18n.global.locale.value = 'en'
    language.value = 'en'
    me.value = null
  })

  it.each([['en', enWords], ['es', esWords]] as const)('shows the demo line and its second line in %s, hides Accounts and keeps settings to one run', async (lang, words) => {
    stubBackend(true, 'PowerUser')
    const host = await mountApp(lang)
    expect(host.querySelector('[data-testid=demo-line]')?.textContent?.trim()).toBe(words.app.demo)
    expect(host.querySelector('[data-testid=demo-line-2]')?.textContent?.trim()).toBe(words.app.demoServer)
    const tabs = [...host.querySelectorAll('[role=tab]')].map(t => t.textContent?.trim())
    expect(tabs).not.toContain(words.tabs.accounts)
    expect(tabs).toContain(words.tabs.settings)
    expect(host.querySelector('[data-testid=mode]')).toBeNull() // the mode switch lives on Accounts
    expect(host.querySelector('[data-testid=who]')?.textContent).toBe(`${words.app.visitor}, ${words.calc.role.poweruser}`)
    await vi.waitFor(() => expect(host.querySelector('[data-testid=settings-editable]')?.textContent).toBe(words.settings.demo))
  })

  it('shows no demo lines with the flag off, and Accounts for the solo Admin as before', async () => {
    stubBackend(false, 'Admin')
    const host = await mountApp('en')
    expect(host.querySelector('[data-testid=demo-line]')).toBeNull()
    expect(host.querySelector('[data-testid=demo-line-2]')).toBeNull()
    const tabs = [...host.querySelectorAll('[role=tab]')].map(t => t.textContent?.trim())
    expect(tabs).toContain(enWords.tabs.accounts)
    expect(host.querySelector('[data-testid=who]')?.textContent).toBe(enWords.app.solo)
    await vi.waitFor(() => expect(host.querySelector('[data-testid=settings-editable]')?.textContent).toBe(enWords.settings.editable))
  })

  it('names a demo visitor\'s runs as run on the public demo, in either language', () => {
    expect(personName('Public demo visitor', 'saved.solo', 'saved.demo')).toBe(enWords.saved.demo)
    i18n.global.locale.value = 'es'
    expect(personName('Public demo visitor', 'saved.solo', 'saved.demo')).toBe(esWords.saved.demo)
    expect(personName('Public demo visitor')).toBe(esWords.words.people.demo)
  })

  it('makes the method pick a change for this run only, and saves no settings', async () => {
    me.value = { mode: 'solo', signed_in: true, role: 'PowerUser', configurator: true, demo: true, app_version: '1' }
    const own = { wire_list: { format: 'text', content: 'From,To,Gauge\nA1,B1,14', filename: '' }, length_unit: 'ft' }
    const calls: { path: string, method: string, body?: any }[] = []
    vi.stubGlobal('fetch', vi.fn(async (path: string, init?: RequestInit) => {
      const p = String(path)
      const body = init?.body ? JSON.parse(String(init.body)) : undefined
      calls.push({ path: p, method: init?.method ?? 'GET', body })
      if (p.startsWith('/api/last-inputs'))
        return json(own)
      if (p.startsWith('/api/wire-list'))
        return json(gridTable)
      if (p.startsWith('/api/preview') && !body?.overrides?.method_by_product)
        return json({ detail: 'Method per product type for Standard panel is not set.' }, 422, { 'X-Problem': 'method-not-set' })
      return json(preview)
    }))
    const settings = { version, settings: seed, differs_from_default: [], editable: false, source_tags: [], roles: [], current_year: 2027 }
    const host = mountInto(RunScreen, { settings, configurator: true })
    await vi.waitFor(() => expect(host.querySelector('[data-testid=method-pick]')).not.toBeNull(), { timeout: 3000 })
    expect(host.querySelector('[data-testid=method-pick] p')?.textContent).toContain('your pick is a change for this run only')
    ;(host.querySelector('[data-method=formboard]') as HTMLButtonElement).click()
    await vi.waitFor(() => expect(calls.some(c => c.body?.overrides?.method_by_product?.standard === 'formboard')).toBe(true), { timeout: 3000 })
    expect(calls.some(c => c.method === 'PUT')).toBe(false)
    expect(host.querySelector('#one-key-0')).not.toBeNull() // listed under the changes for this run, as any one-run change
  })
})

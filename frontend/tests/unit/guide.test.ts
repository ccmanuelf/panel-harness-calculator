import type { Role } from '@/api'
import { createApp, h } from 'vue'
import { describe, expect, it } from 'vitest'
import { i18n, language } from '@/i18n'
import GuideScreen from '@/screens/GuideScreen.vue'
import { splitGuide } from '@/lib/guide'
import en from '@/guide/en.md?raw'
import es from '@/guide/es.md?raw'
import appVue from '@/App.vue?raw'
import enWords from '@/locales/en.json'
import esWords from '@/locales/es.json'

function render(role: Role | null) {
  const host = document.createElement('div')
  document.body.append(host)
  createApp({ render: () => h(GuideScreen, { role }) }).use(i18n).mount(host)
  return host.textContent ?? ''
}

describe('the User Guide', () => {
  it('splits off the PowerUser part in both languages', () => {
    expect(splitGuide(en).powerUser.startsWith('## For PowerUser and Admin')).toBe(true)
    expect(splitGuide(es).powerUser.startsWith('## Para Usuario avanzado y Administrador')).toBe(true)
    expect(splitGuide(en).everyone).not.toContain('Labor cost per area')
  })

  it('shows the PowerUser part, with its worked examples, only to PowerUser and Admin', () => {
    language.value = 'en'
    expect(render('Creator')).not.toContain('For PowerUser and Admin')
    expect(render('Reader')).not.toContain('Expect cost per unit')
    expect(render('PowerUser')).toContain('Expect cost per unit: 67.98')
    expect(render('Admin')).toContain('For PowerUser and Admin')
    language.value = 'es'
    expect(render('Creator')).not.toContain('Para Usuario avanzado')
    expect(render('Admin')).toContain('Esperado costo por unidad: 67.98')
    language.value = 'en'
  })
})

// The guide covers every part of the app (the owner, Dec 24: "each and every portion of the app"). Every tab the app
// draws has a heading that names it, in both languages (the Guide tab is the guide's own title), and every control
// and panel below is named in bold in both guides, by the words the screen shows, so a renamed label fails here until
// the guide follows.
const GUIDES = { en, es } as const
const LOCALES = { en: enWords, es: esWords } as const
const SHOWN = [
  // the app bar and the tabs
  'shell.apiConnected', 'shell.apiUnreachable', 'shell.dark', 'shell.motion', 'app.signOut',
  // This week
  'simple.listHead', 'simple.demandHead', 'simple.peopleHead', 'simple.startOwn', 'simple.sampleBack',
  'simple.readerOpen', 'simple.label', 'simple.areasHead', 'simple.how', 'simple.uses', 'simple.plannerShort',
  'run.file', 'run.clearFile', 'run.listUnit',
  // Calculate
  'run.startOwn', 'run.loadSample', 'run.clear', 'run.keepEditing', 'calc.undo', 'calc.guide.name', 'calc.guide.on',
  'calc.guide.off', 'run.title', 'run.wireList', 'run.name', 'run.what', 'run.description', 'run.productType',
  'run.demand', 'run.planYear', 'run.elevations', 'run.jumpers', 'run.labeling', 'run.cutting', 'run.crew',
  'run.jobUnits', 'run.save', 'run.savedButton',
  // the wire-list grid
  'wireGrid.more', 'wireGrid.fewer', 'wireGrid.add', 'wireGrid.removeNone',
  // the answer, the Areas panel and the detail under it
  'answer.label', 'calc.seeTheMath', 'side.title', 'side.limit', 'side.perUnit', 'calc.fold.showMath', 'calc.fold.show',
  'calc.fold.hide', 'defaults.title', 'result.warnings', 'result.capacity', 'result.ramp', 'result.material',
  'result.lines', 'result.drivers', 'result.changed', 'result.legacyDiffs',
  // saved results and exports
  'saved.name', 'saved.product', 'saved.limit', 'saved.hours', 'saved.by', 'saved.at', 'saved.open',
  'result.export.pdf', 'result.export.xlsx', 'result.export.csv', 'result.export.json',
  // settings, sign-in and accounts
  'settings.estimate', 'settings.versions', 'signIn.title', 'signIn.username', 'signIn.password', 'accounts.toTeam',
  'accounts.toSolo', 'accounts.active', 'accounts.inactive', 'accounts.deactivate', 'accounts.activate',
  'accounts.setPassword', 'accounts.add',
]
// What only a PowerUser or Admin sees (the setting editor, the method pick, the one-run changes and the costs) is named
// in the guide's PowerUser part, which no one else is shown (splitGuide), and nowhere before it.
const POWER_ONLY = [
  'settings.edit', 'settings.value', 'settings.note', 'settings.changeNote', 'settings.save', 'settings.cancel',
  'run.methods.formboard', 'run.methods.point_to_point', 'run.oneRun.title', 'run.oneRun.add', 'run.oneRun.setting',
  'run.oneRun.value', 'result.col.cost', 'result.col.rate', 'result.col.price', 'side.cost',
]
const at = (messages: object, path: string) => path.split('.').reduce<any>((v, k) => v?.[k], messages) as string
const headings = (text: string) => [...text.matchAll(/^#{1,2} (.+)$/gm)].map(m => m[1]!.toLowerCase())
const bold = (text: string) => new Set([...text.matchAll(/\*\*(.+?)\*\*/g)].map(m => m[1]!))

describe('the User Guide covers every part of the app', () => {
  const tabs = [...appVue.matchAll(/<TabsTrigger[^>]*>\{\{ t\('tabs\.(\w+)'\) \}\}<\/TabsTrigger>/g)].map(m => m[1]!)

  it('reads the app\'s tabs from App.vue', () => {
    expect(tabs).toEqual(['simple', 'run', 'saved', 'settings', 'accounts', 'guide'])
  })

  for (const lang of ['en', 'es'] as const) {
    it(`gives every tab a heading that names it, in ${lang}`, () => {
      const names = headings(GUIDES[lang])
      for (const tab of tabs) {
        const name = at(LOCALES[lang], `tabs.${tab}`).toLowerCase()
        expect(names.some(h => h.includes(name)), `${lang}: ${name}`).toBe(true)
      }
    })

    it(`names every control and panel by its on-screen words, in ${lang}`, () => {
      const named = bold(GUIDES[lang])
      const missing = [...tabs.map(tab => `tabs.${tab}`), ...SHOWN].filter(path => !named.has(at(LOCALES[lang], path)))
      expect(missing).toEqual([])
    })

    it(`names what only a PowerUser or Admin sees in the PowerUser part alone, in ${lang}`, () => {
      const { everyone, powerUser } = splitGuide(GUIDES[lang])
      const inPart = bold(powerUser)
      const before = bold(everyone)
      expect(POWER_ONLY.filter(path => !inPart.has(at(LOCALES[lang], path)))).toEqual([])
      expect(POWER_ONLY.filter(path => before.has(at(LOCALES[lang], path)))).toEqual([])
    })
  }
})

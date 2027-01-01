import type { RunFields } from '@/lib/run'
import type { SimpleOrder } from '@/lib/simple'
import { createApp, h, nextTick, ref } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { i18n, language } from '@/i18n'
import { asText } from '@/lib/formula'
import { areasFor, blankFields, fromInputs, SAMPLE_CREW, SAMPLE_METHOD, toInputs } from '@/lib/run'
import { blankOrder, gapFormula, SAMPLE_WEEK, sampleOrder, shopAreas, simpleBody, unreadableInputs, weekAnswer } from '@/lib/simple'
import { useUndoNote } from '@/composables/useUndoNote'
import RunScreen from '@/screens/RunScreen.vue'
import SimpleScreen from '@/screens/SimpleScreen.vue'
import en from '@/guide/en.md?raw'
import es from '@/guide/es.md?raw'
import seedFile from '../../../backend/app/seed/defaults.json'
import preview from '../fixtures/preview-example.json'

// The simple first screen sends the planner's own request body for the same order (the owner's rule, Dec 23: the
// figures must not change). These tests build the planner's body the way the Run screen builds it, from the fields a
// person would type there, and hold the simple screen's body equal to it for a few hundred generated orders.

const seed = JSON.parse(JSON.stringify(seedFile.settings)) as Record<string, any>
const SAMPLE = { name: 'Sample control cabinet', product: 'Control cabinet, model CC-500', description: 'Made-up product for the published sample cabinet' }

function settingsWith(methods: Record<string, string | null>, product = 'standard', areaMap = seed.area_map.value) {
  const s = JSON.parse(JSON.stringify(seed))
  s.method_by_product.value = { ...s.method_by_product.value, ...methods }
  s.run_defaults.value.product_type = product
  s.area_map.value = areaMap
  return s
}

// The screens' wire-list grid asks the server to read the list (POST /api/wire-list) beside the live answer; these
// tests stub the answer's route, so the grid's reading gets a one-row table and is left out of what they count.
const gridTable = { header: ['From device', 'To device'], columns: { from_device: 0, to_device: 1 }, rows: [['TB1', 'K1']], missing: [], marks: [] }
function withGrid(inner: (path: string, init: RequestInit) => Promise<Response>) {
  return vi.fn(async (path: string, init: RequestInit) => (String(path).includes('/api/wire-list')
    ? new Response(JSON.stringify(gridTable), { status: 200, headers: { 'Content-Type': 'application/json' } })
    : inner(path, init)))
}

// A small seeded generator (mulberry32), so every run checks the same orders.
function generator(seedValue: number) {
  let a = seedValue
  return () => {
    a |= 0
    a = (a + 0x6D2B79F5) | 0
    let x = Math.imul(a ^ (a >>> 15), 1 | a)
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296
  }
}

// The planner, as a person fills it for the same order: the list and its unit, the demand, the same people in each
// people field the planner shows except Engineering's, and every other field left blank. The sample carries its words
// and its own method (the owner, Dec 23), so the planner shows that method's people fields and says it is the sample.
function plannerBody(o: SimpleOrder, settings: Record<string, any>) {
  const product = String(settings.run_defaults.value.product_type)
  const method = o.sample ? SAMPLE_METHOD : settings.method_by_product.value[product]
  const engineering = method ? settings.area_map.value[method].engineering : null
  const f: RunFields = blankFields(o.listUnit)
  f.pasted = o.pasted
  f.file = o.file
  f.demand = o.demand
  for (const area of areasFor(settings, product, o.sample)) {
    if (area !== engineering && o.people.trim())
      f.headcount[area] = o.people
  }
  if (o.sample)
    Object.assign(f, SAMPLE)
  return toInputs(f, {}, o.sample)
}

describe('the simple first screen\'s request', () => {
  it('is the planner\'s request for the same order, over 240 generated orders', () => {
    const next = generator(20261223)
    const pick = <T>(items: readonly T[]) => items[Math.floor(next() * items.length)]!
    const numbers = ['', '1', '4', '0', '0.5', '2,5', '12.25', '1,200.5', '999999', '1000000', '  7 ', 'four', '-3', '1e3', '3.']
    const lists = ['', 'From device,To device\nTB1,K1', '  \n', 'a\tb\n1\t2', 'x'.repeat(5000)]
    const renamed = { ...seed.area_map.value, formboard: { engineering: 'Office', assembly: 'Board bay', mounting: 'Line 2', prep_pack: 'Line 2' } }
    let checked = 0
    for (let i = 0; i < 240; i += 1) {
      const settings = settingsWith(
        { standard: pick(['formboard', 'point_to_point', null] as const), back: pick(['formboard', 'point_to_point', null] as const), side: pick(['formboard', null] as const) },
        pick(['standard', 'back', 'side'] as const),
        next() < 0.2 ? renamed : seed.area_map.value,
      )
      const file = next() < 0.15 ? { name: 'list.xlsx', format: 'xlsx' as const, content: 'UEsDBA==' } : null
      const order: SimpleOrder = { pasted: pick(lists), file, listUnit: pick(['ft', 'm'] as const), demand: pick(numbers), people: pick(numbers), sample: next() < 0.25 }
      expect(simpleBody(order, settings, SAMPLE)).toEqual(plannerBody(order, settings))
      checked += 1
    }
    expect(checked).toBe(240)
  })

  it('gives the people to each shop area only; Engineering keeps its setting', () => {
    const formboard = settingsWith({ standard: 'formboard' })
    const p2p = settingsWith({ standard: 'point_to_point' })
    expect(shopAreas(formboard, 'standard')).toEqual(['Formboard area', 'Panel area'])
    expect(shopAreas(p2p, 'standard')).toEqual(['Panel area'])
    expect(shopAreas(settingsWith({ standard: null }), 'standard')).toEqual([])
    const order = { ...blankOrder('ft'), pasted: 'x', demand: '4', people: '3' }
    expect(simpleBody(order, formboard, SAMPLE).headcount).toEqual({ 'Formboard area': 3, 'Panel area': 3 })
    expect(simpleBody(order, p2p, SAMPLE).headcount).toEqual({ 'Panel area': 3 })
    // Blank people: no area is sent, so each takes the run default, as a blank field on the planner does.
    expect(simpleBody({ ...order, people: '' }, formboard, SAMPLE).headcount).toEqual({})
  })

  it('opens the planner with the same order: the body read back into the planner\'s fields sends the same body', () => {
    const settings = settingsWith({ standard: 'formboard' })
    for (const order of [sampleOrder('a,b\n1,2'), { ...blankOrder('m'), pasted: 'x', demand: '2.5', people: '4' }, { ...blankOrder('ft'), file: { name: 'l.xlsx', format: 'xlsx' as const, content: 'UEs=' }, demand: '6' }]) {
      const body = simpleBody(order, settings, SAMPLE)
      // The planner's fill takes the sample's flag beside the body, as App.vue passes it.
      expect(toInputs(fromInputs(body, 'ft'), {}, order.sample)).toEqual(body)
    }
  })

  it('starts the sample with a week typed in, which the planner\'s own sample leaves blank', () => {
    expect(SAMPLE_WEEK).toEqual({ demand: '1', people: '3' })
    // The sample carries its own method, point-to-point, even where the site set formboard (the owner, Dec 23), so its
    // three people go to that method's one shop area.
    const formboard = settingsWith({ standard: 'formboard' })
    const body = simpleBody(sampleOrder('a,b\n1,2'), formboard, SAMPLE)
    expect(body).toMatchObject({ ...SAMPLE, demand: 1, sample: true })
    expect(body.headcount).toEqual({ 'Panel area': 3 })
    // The planner's sample body: the same list and words, demand and people blank.
    const planners = plannerBody({ ...sampleOrder('a,b\n1,2'), demand: '', people: '' }, formboard)
    expect(planners).toMatchObject({ ...SAMPLE, demand: null, sample: true })
    expect(planners.headcount).toEqual({})
  })

  it('carries the sample\'s own method while it is untouched, on a fresh install too, and drops it on any change', () => {
    expect(SAMPLE_METHOD).toBe('point_to_point')
    // Its crew too (the owner, Jan 1, 2027: "Sample experienced"); the body leaves the crew blank, the server sets it.
    expect(SAMPLE_CREW).toBe('experienced')
    const fresh = settingsWith({ standard: null })
    const sample = simpleBody(sampleOrder('a,b\n1,2'), fresh, SAMPLE)
    expect(sample.sample).toBe(true)
    expect(sample.headcount).toEqual({ 'Panel area': 3 })
    expect(shopAreas(fresh, 'standard', true)).toEqual(['Panel area'])
    // Edited, the order is the person's own: no sample key at all, and the site's method (none here) gives the areas.
    const own = simpleBody({ ...sampleOrder('a,b\n1,2'), demand: '2', sample: false }, fresh, SAMPLE)
    expect('sample' in own).toBe(false)
    expect(own.headcount).toEqual({})
    const formboard = simpleBody({ ...sampleOrder('a,b\n1,2'), sample: false }, settingsWith({ standard: 'formboard' }), SAMPLE)
    expect('sample' in formboard).toBe(false)
    expect(formboard.headcount).toEqual({ 'Formboard area': 3, 'Panel area': 3 })
  })

  it('names an input that is not a number, so nothing is sent', () => {
    expect(unreadableInputs({ ...blankOrder('ft'), demand: 'four', people: '2' })).toEqual(['demand'])
    expect(unreadableInputs({ ...blankOrder('ft'), demand: '4', people: 'x' })).toEqual(['people'])
    expect(unreadableInputs({ ...blankOrder('ft'), demand: '', people: '' })).toEqual([])
  })
})

describe('the simple first screen\'s answer', () => {
  const view = JSON.parse(JSON.stringify(preview))
  const names = { limit: 'Units per week, limiting area', demand: 'Demand (units per week)', spare: 'Units per week to spare', short: 'Units per week short' }

  it('reads the capacity and the demand from the server\'s answer, and the gap is their difference as shown', () => {
    const week = weekAnswer(view)!
    expect(week.capacity).toBeCloseTo(29.80756586157016, 12)
    expect(week).toMatchObject({ demand: 4, enough: true })
    const spare = gapFormula(week, names, 'units')
    expect(asText(spare.formula)).toBe('Units per week to spare = ((Units per week, limiting area) − (Demand (units per week)))')
    expect(asText(spare.values)).toBe('= ((29.81) − (4)) = 25.81')
    const short = gapFormula({ capacity: week.capacity, demand: 40, enough: false }, names, 'units')
    expect(asText(short.values)).toBe('= ((40) − (29.81)) = 10.19')
    expect(weekAnswer(null)).toBeNull()
  })

  it('writes a gap of a thousand or more with the page\'s thousands separator, as the planner\'s math does', () => {
    const big = gapFormula({ capacity: 29.80756586157016, demand: 1250, enough: false }, names, 'units')
    expect(asText(big.values)).toBe('= ((1,250) − (29.81)) = 1,220.19')
  })
})

// The guide's worked example for this screen, read from its text in both languages. The figures are checked against
// the real backend by backend/tests/test_simple_screen.py; here, the body the screen builds from the example's inputs.
const SIMPLE_KEYS = {
  en: { list: 'Wire list', method: 'Method', demand: 'Units this week', people: 'People in each shop area' },
  es: { list: 'Lista de cables', method: 'Método', demand: 'Unidades esta semana', people: 'Personas en cada área del taller' },
}
function simpleExample(text: string, lang: 'en' | 'es') {
  const block = /^```simple\n(.*?)^```$/ms.exec(text)![1]!
  const read = (label: string) => block.split('\n').find(line => line.startsWith(`${label}:`))!.split(':')[1]!.trim()
  const keys = SIMPLE_KEYS[lang]
  return { list: read(keys.list), method: read(keys.method), demand: read(keys.demand), people: read(keys.people) }
}

describe('the guide\'s example for the simple first screen', () => {
  it('is in both guides with the same numbers, and the screen sends its people to the shop areas only', () => {
    const english = simpleExample(en, 'en')
    const spanish = simpleExample(es, 'es')
    expect([english.demand, english.people]).toEqual([spanish.demand, spanish.people])
    expect(english.method).toBe('formboard')
    const body = simpleBody({ ...blankOrder('ft'), pasted: 'x', demand: english.demand, people: english.people }, settingsWith({ standard: 'formboard' }), SAMPLE)
    expect(body.demand).toBe(Number(english.demand))
    expect(body.headcount).toEqual({ 'Formboard area': Number(english.people), 'Panel area': Number(english.people) })
    expect(body.plan_year).toBeNull()
  })
})

describe('the simple first screen, mounted', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    language.value = 'en'
  })

  function mount(props: Record<string, unknown>) {
    const host = document.createElement('div')
    document.body.append(host)
    createApp({ render: () => h(SimpleScreen as never, props) }).use(i18n).mount(host)
    return host
  }
  const settings = { version: { id: 1, created_at: '', created_by: '', note: '' }, settings: settingsWith({ standard: 'formboard' }), differs_from_default: [], editable: true, source_tags: [], roles: [], current_year: 2027 }

  it('shows a Reader the note and a way to saved results, and sends nothing', async () => {
    const fetch = vi.fn()
    vi.stubGlobal('fetch', fetch)
    const host = mount({ settings, canRun: false, configurator: false })
    await nextTick()
    expect(host.querySelector('[data-testid=simple-question]')?.textContent).toBe('Can my crew build this week\'s units?')
    expect(host.querySelector('[data-testid=simple-reader]')?.textContent).toContain('Your account reads saved results.')
    expect(host.querySelector('[data-testid=simple-inputs]')).toBeNull()
    await new Promise(resolve => setTimeout(resolve, 400))
    expect(fetch).not.toHaveBeenCalled()
  })

  it('asks the planner\'s route and answers yes with what is to spare, in English and Spanish', async () => {
    const sent: unknown[] = []
    vi.stubGlobal('fetch', withGrid(async (_path: string, init: RequestInit) => {
      sent.push(JSON.parse(String(init.body)))
      return new Response(JSON.stringify(preview), { status: 200, headers: { 'Content-Type': 'application/json' } })
    }))
    const host = mount({ settings, canRun: true, configurator: true })
    await vi.waitFor(() => expect(host.querySelector('[data-testid=simple-verdict]')).not.toBeNull())
    expect(host.querySelector('[data-testid=answer-value]')?.textContent).toBe('29.81')
    expect(host.querySelector('[data-testid=simple-verdict]')?.textContent).toBe('Yes: 25.81 units a week to spare.')
    expect(host.querySelector('[data-testid=simple-condition]')?.textContent).toContain('With 1 person in each shop area, Engineering at its setting and the work at the 85 % target efficiency')
    expect(host.querySelector('[data-area="Formboard area"]')?.classList.contains('limit')).toBe(true)
    // The sample's body: the planner's sample with its week typed in (one unit, three people in each shop area of its own
    // method, point-to-point, though this site set formboard), saying it is the sample.
    expect(sent[0]).toMatchObject({ name: 'Sample control cabinet', demand: 1, plan_year: null, length_unit: 'ft', sample: true })
    expect((sent[0] as { headcount: object }).headcount).toEqual({ 'Panel area': 3 })
    expect(host.querySelector('[data-testid=sample-note]')?.textContent).toContain('Its week is made up too: 1 unit and 3 people in each shop area.')
    expect((host.querySelector('[data-testid=simple-demand]') as HTMLInputElement).value).toBe('1')
    expect((host.querySelector('[data-testid=simple-people]') as HTMLInputElement).value).toBe('3')
    language.value = 'es'
    await vi.waitFor(() => expect(host.querySelector('[data-testid=simple-verdict]')?.textContent).toBe('Sí: sobran 25.81 unidades por semana.'))
    expect(host.querySelector('[data-testid=sample-note]')?.textContent).toContain('Su semana también es inventada: 1 unidad y 3 personas en cada área del taller.')
    expect(host.querySelector('[data-testid=simple-question]')?.textContent).toBe('¿Puede mi cuadrilla armar 1 unidad esta semana?')
    // A typed week makes the order the person's own (rule 15), as a change to the list does.
    const demand = host.querySelector('[data-testid=simple-demand]') as HTMLInputElement
    demand.value = '2'
    demand.dispatchEvent(new Event('input'))
    await nextTick()
    expect(host.querySelector('[data-testid=sample-note]')?.textContent).not.toContain('Su semana')
    expect(host.querySelector('[data-testid=simple-question]')?.textContent).toBe('¿Puede mi cuadrilla armar 2 unidades esta semana?')
  })

  it('stops as the planner stops on a product type with no method, holds no pick, and sends a configurator to the planner', async () => {
    const methods: string[] = []
    const sent: Record<string, unknown>[] = []
    vi.stubGlobal('fetch', withGrid(async (_path: string, init: RequestInit) => {
      methods.push(init.method ?? 'GET')
      sent.push(JSON.parse(String(init.body)))
      return new Response(JSON.stringify({ detail: 'Method per product type for Standard panel is not set.' }), { status: 422, headers: { 'Content-Type': 'application/json', 'X-Problem': 'method-not-set' } })
    }))
    const fresh = { ...settings, settings: settingsWith({ standard: null }) }
    const opened: unknown[][] = []
    const host = document.createElement('div')
    document.body.append(host)
    createApp({ render: () => h(SimpleScreen as never, { settings: fresh, canRun: true, configurator: true, onOpenPlanner: (...args: unknown[]) => opened.push(args) }) }).use(i18n).mount(host)
    // The untouched sample carries its own method; a typed value makes the order the person's own, which stops. (The
    // screens mounted by the tests above stay mounted and may ask too, so this one's asks are told apart by demand.)
    await vi.waitFor(() => expect(sent.some(b => b.sample === true && b.demand === 1)).toBe(true))
    const before = sent.length
    const demand = host.querySelector('[data-testid=simple-demand]') as HTMLInputElement
    demand.value = '1'
    demand.dispatchEvent(new Event('input'))
    await vi.waitFor(() => expect(sent.slice(before).some(b => b.demand === 1 && !('sample' in b))).toBe(true))
    await vi.waitFor(() => expect(host.querySelector('[data-testid=simple-method-stop]')).not.toBeNull())
    expect(host.querySelector('[data-testid=simple-problems]')?.textContent).toContain('Method per product type for Standard panel is not set.')
    expect(host.querySelector('[data-testid=answer-empty]')?.textContent).toBe('Method per product type for Standard panel is not set.')
    // No pick of anything on the quick screen (the owner, Dec 23): no method buttons, no select but the list's unit.
    expect(host.querySelector('[data-method]')).toBeNull()
    expect([...host.querySelectorAll('select')].map(s => s.id)).toEqual(['simple-list-unit'])
    expect(host.querySelector('[data-testid=simple-method-stop]')?.textContent).toContain('Pick it on the full planner')
    ;(host.querySelector('[data-testid=simple-stop-planner]') as HTMLButtonElement).click()
    expect(opened).toHaveLength(1)
    expect(opened[0]![0]).toMatchObject({ demand: 1 })
    expect((opened[0]![0] as { headcount: object }).headcount).toEqual({})
    expect(opened[0]![1]).toBe(false)
    // The people go along as typed, for the planner to put in each shop area once its pick gives the method's areas.
    expect(opened[0]![2]).toBe('3')
    expect(methods.every(m => m === 'POST')).toBe(true)
  })

  it('knows Engineering by its area only: at a 100 % target every area\'s efficiency is 1, and the shop areas stay shop areas', async () => {
    const full = JSON.parse(JSON.stringify(preview))
    full.result.demand = 40
    for (const a of full.result.areas)
      a.efficiency = 1
    vi.stubGlobal('fetch', withGrid(async () => new Response(JSON.stringify(full), { status: 200, headers: { 'Content-Type': 'application/json' } })))
    const host = mount({ settings, canRun: true, configurator: true })
    await vi.waitFor(() => expect(host.querySelector('[data-testid=simple-verdict]')).not.toBeNull())
    const limit = full.result.limit_area as string
    expect(limit).not.toBe('Engineering')
    expect(host.querySelector('[data-testid=simple-verdict]')?.textContent).toContain(`More people in ${limit} raise this`)
    // Only Engineering's tile reads "at its setting", and the condition names the shop areas' people, not Engineering's.
    const atSetting = [...host.querySelectorAll('[data-testid=simple-areas] li')].filter(li => li.querySelector('.muted')).map(li => li.getAttribute('data-area'))
    expect(atSetting).toEqual(['Engineering'])
    expect(host.querySelector('[data-testid=simple-condition]')?.textContent).toContain('With 1 person in each shop area, Engineering at its setting')
  })

  it('answers with the sample on a fresh install, says the method is the sample\'s own, and opens the planner on the sample', async () => {
    // The server's answer for the untouched sample: its own method, recorded as a one-run change of the sample's.
    const answer = JSON.parse(JSON.stringify(preview))
    answer.result.method = 'point_to_point'
    answer.differs_from_default = [{ ...answer.differs_from_default[0], value: { ...answer.differs_from_default[0].value, standard: 'point_to_point' }, one_run: true, scope: 'sample', sample_key: 'standard' }]
    const sent: Record<string, unknown>[] = []
    vi.stubGlobal('fetch', withGrid(async (_path: string, init: RequestInit) => {
      sent.push(JSON.parse(String(init.body)))
      return new Response(JSON.stringify(answer), { status: 200, headers: { 'Content-Type': 'application/json' } })
    }))
    const opened: unknown[][] = []
    const host = document.createElement('div')
    document.body.append(host)
    const fresh = { ...settings, settings: settingsWith({ standard: null }) }
    createApp({ render: () => h(SimpleScreen as never, { settings: fresh, canRun: true, configurator: true, onOpenPlanner: (...args: unknown[]) => opened.push(args) }) }).use(i18n).mount(host)
    await vi.waitFor(() => expect(host.querySelector('[data-testid=simple-verdict]')).not.toBeNull())
    expect(host.querySelector('[data-testid=simple-method-stop]')).toBeNull()
    expect(sent.at(-1)).toMatchObject({ sample: true, demand: 1, headcount: { 'Panel area': 3 } })
    expect(host.querySelector('#simple-people-help')?.textContent).toContain('Panel area')
    expect(host.querySelector('[data-use="product"]')?.textContent).toBe('Standard panel · Point-to-point wiring (the sample\'s own)')
    language.value = 'es'
    await vi.waitFor(() => expect(host.querySelector('[data-use="product"]')?.textContent).toBe('Tablero estándar · Cableado punto a punto (el propio de la muestra)'))
    ;(host.querySelector('[data-testid=simple-open-planner]') as HTMLButtonElement).click()
    expect(opened.at(-1)![1]).toBe(true)
    expect(opened.at(-1)![0]).toMatchObject({ sample: true, headcount: { 'Panel area': 3 } })
  })

  it('tells everyone else who sets the method', async () => {
    vi.stubGlobal('fetch', withGrid(async () => new Response(JSON.stringify({ detail: 'x' }), { status: 422, headers: { 'Content-Type': 'application/json', 'X-Problem': 'method-not-set' } })))
    const host = mount({ settings: { ...settings, settings: settingsWith({ standard: null }) }, canRun: true, configurator: false })
    await vi.waitFor(() => expect(host.querySelector('[data-testid=simple-method-stop]')?.textContent).toBe('Ask a PowerUser or Admin to set it.'))
    expect(host.querySelector('[data-method]')).toBeNull()
  })
})

describe('the full planner, filled from the simple first screen', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    useUndoNote().close(false)
  })

  const version = { id: 1, created_at: '', created_by: '', note: '' }
  const answer = (settings: Record<string, any>) => ({ version, settings, differs_from_default: [], editable: true, source_tags: [], roles: [], current_year: 2027 })

  // The list the planner's wire-list grid last asked the server to read: the list the planner holds.
  const grid = { read: [] as string[] }
  const table = { header: ['From device', 'To device'], columns: { from_device: 0, to_device: 1 }, rows: [['TB1', 'K1']], missing: [], marks: [] }
  function mountPlanner(settings: ReturnType<typeof ref>, last: object) {
    grid.read = []
    vi.stubGlobal('fetch', vi.fn(async (path: string, init?: RequestInit) => {
      if (String(path).includes('/api/wire-list'))
        grid.read.push(JSON.parse(String(init!.body)).content)
      const json = String(path).includes('/api/last-inputs') ? last : String(path).includes('/api/wire-list') ? table : preview
      return new Response(JSON.stringify(json), { status: 200, headers: { 'Content-Type': 'application/json' } })
    }))
    const planner = ref<InstanceType<typeof RunScreen> | null>(null)
    const host = document.createElement('div')
    document.body.append(host)
    createApp({ render: () => h(RunScreen as never, { ref: planner, settings: settings.value, configurator: true }) }).use(i18n).mount(host)
    return { host, planner }
  }
  const people = (host: HTMLElement) => Object.fromEntries([...host.querySelectorAll<HTMLInputElement>('input[id^=run-people-]')].map(i => [i.id.slice(11), i.value]))

  it('puts the typed people in each shop area once a pick gives the method\'s areas, Engineering\'s left blank', async () => {
    const settings = ref(answer(settingsWith({ standard: null })))
    const { host, planner } = mountPlanner(settings, {})
    await vi.waitFor(() => expect(host.querySelector('[data-testid=wire-list]')).not.toBeNull())
    const order = { ...blankOrder('ft'), pasted: 'From device,To device\nTB1,K1', demand: '4', people: '3' }
    const body = simpleBody(order, settings.value.settings, SAMPLE)
    expect(body.headcount).toEqual({})
    planner.value!.fill(body, false, order.people)
    await nextTick()
    expect(people(host)).toEqual({})
    // The pick on the planner saves a settings version; the app reloads the settings and the method's areas appear.
    settings.value = answer(settingsWith({ standard: 'formboard' }))
    await nextTick()
    await nextTick()
    expect(people(host)).toEqual({ 'Engineering': '', 'Formboard area': '3', 'Panel area': '3' })
    await vi.waitFor(() => expect(grid.read.at(-1)).toBe(order.pasted))
  })

  it('shows the undo note when the fill replaces the person\'s own inputs, and Undo brings them back', async () => {
    const settings = ref(answer(settingsWith({ standard: 'formboard' })))
    const own = { name: 'Mine', demand: 7, headcount: { 'Panel area': 5 }, length_unit: 'ft', wire_list: { format: 'text', content: 'a,b\n1,2', filename: '' } }
    const { host, planner } = mountPlanner(settings, own)
    await vi.waitFor(() => expect(grid.read.at(-1)).toBe('a,b\n1,2'))
    const note = useUndoNote()
    expect(note.current.value).toBeNull()
    const order = { ...blankOrder('ft'), pasted: 'x,y\n3,4', demand: '2', people: '4' }
    planner.value!.fill(simpleBody(order, settings.value.settings, SAMPLE), false, order.people)
    await nextTick()
    await vi.waitFor(() => expect(grid.read.at(-1)).toBe('x,y\n3,4'))
    expect(people(host)).toEqual({ 'Engineering': '', 'Formboard area': '4', 'Panel area': '4' })
    expect(note.current.value).toMatchObject({ text: 'The job from This week replaced your inputs.', undoLabel: 'Undo opening the job from This week' })
    note.undo()
    await nextTick()
    await vi.waitFor(() => expect(grid.read.at(-1)).toBe('a,b\n1,2'))
    expect(people(host)).toEqual({ 'Engineering': '', 'Formboard area': '', 'Panel area': '5' })
    expect((host.querySelector('#run-demand') as HTMLInputElement).value).toBe('7')
  })

  it('takes the sample from This week as the sample: its own method\'s people fields, the flag sent, the change named', async () => {
    const answer = JSON.parse(JSON.stringify(preview))
    answer.differs_from_default = [{ ...answer.differs_from_default[0], value: { ...answer.differs_from_default[0].value, standard: 'point_to_point' }, one_run: true, scope: 'sample', sample_key: 'standard' }]
    const sent: Record<string, unknown>[] = []
    vi.stubGlobal('fetch', vi.fn(async (path: string, init?: RequestInit) => {
      if (String(path).includes('/api/preview'))
        sent.push(JSON.parse(String(init!.body)))
      const json = String(path).includes('/api/last-inputs') ? {} : String(path).includes('/api/wire-list') ? gridTable : answer
      return new Response(JSON.stringify(json), { status: 200, headers: { 'Content-Type': 'application/json' } })
    }))
    const settings = { version, settings: settingsWith({ standard: null }), differs_from_default: [], editable: true, source_tags: [], roles: [], current_year: 2027 }
    const planner = ref<InstanceType<typeof RunScreen> | null>(null)
    const host = document.createElement('div')
    document.body.append(host)
    createApp({ render: () => h(RunScreen as never, { ref: planner, settings, configurator: true }) }).use(i18n).mount(host)
    await vi.waitFor(() => expect(host.querySelector('[data-testid=wire-list]')).not.toBeNull())
    const order = sampleOrder('a,b\n1,2')
    planner.value!.fill(simpleBody(order, settings.settings, SAMPLE), true, order.people)
    await nextTick()
    expect(people(host)).toEqual({ 'Engineering': '', 'Panel area': '3' })
    await vi.waitFor(() => expect(sent.some(b => b.sample === true && b.demand === 1)).toBe(true))
    await vi.waitFor(() => expect(host.querySelector('[data-testid=differences]')?.textContent).toContain('the sample\'s own, this run only'))
    expect(host.querySelector('[data-testid=sample-note]')?.textContent).toContain('Sample: a 500-wire control cabinet.')
    // A change makes it the person's own: the flag goes, and on a fresh install the method's areas go with it.
    const before = sent.length
    const demand = host.querySelector('#run-demand') as HTMLInputElement
    demand.value = '2'
    demand.dispatchEvent(new Event('input'))
    await vi.waitFor(() => expect(sent.slice(before).some(b => b.demand === 2 && !('sample' in b))).toBe(true))
    expect(people(host)).toEqual({})
  })

  it('shows no undo note when the planner held the sample or the same job', async () => {
    const settings = ref(answer(settingsWith({ standard: 'formboard' })))
    const { host, planner } = mountPlanner(settings, {})
    await vi.waitFor(() => expect(host.querySelector('[data-testid=start-own]')).not.toBeNull())
    const note = useUndoNote()
    const order = { ...blankOrder('ft'), pasted: 'x,y\n3,4', demand: '2', people: '4' }
    const body = simpleBody(order, settings.value.settings, SAMPLE)
    planner.value!.fill(body, false, order.people)
    await nextTick()
    expect(note.current.value).toBeNull()
    planner.value!.fill(body, false, order.people)
    await nextTick()
    expect(note.current.value).toBeNull()
  })
})

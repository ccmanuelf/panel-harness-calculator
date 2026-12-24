// @vitest-environment node
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { AREAS_ES, PRODUCTS_ES, STEPS_ES } from '@/lib/names'
import { keyWord, valueWord } from '@/lib/settingValueWords'
import { words } from '@/lib/words'

// Every field name and shipped key or name inside the seed file's values reads in Spanish on the Spanish page, save
// those spelled the same in both languages (SAME); the catalog's shipped parts and items read in Spanish too, its
// codes, gauges and wire ranges, the years and a typed name stay as written, and the English page is unchanged.
const seed = JSON.parse(readFileSync(fileURLToPath(new URL('../../../backend/app/seed/defaults.json', import.meta.url)), 'utf8')).settings
const CATALOG = new Set(['part', 'item', 'code', 'gauge', 'wire_range'])
const SAME = new Set(['ft', 'manual', 'Manual', 'base'])  // the same word in Spanish

function collect() {
  const keys = new Set<string>()
  const values = new Set<string>()
  const walk = (v: unknown, under: string | null) => {
    if (Array.isArray(v))
      v.forEach(x => walk(x, under))
    else if (v && typeof v === 'object')
      Object.entries(v).forEach(([k, x]) => { keys.add(k); walk(x, k) })
    else if (typeof v === 'string' && !CATALOG.has(under ?? ''))
      values.add(v)
  }
  Object.values(seed).forEach((s: any) => walk(s.value, null))
  return { keys: [...keys].filter(k => !/^\d+$/.test(k)), values: [...values] }
}

describe('the words inside a setting\'s value', () => {
  const { keys, values } = collect()

  it('finds the seed file\'s keys and values', () => {
    expect(keys.length).toBeGreaterThan(40)
    expect(values.length).toBeGreaterThan(80)
  })

  it('reads every field name and shipped key in Spanish', () => {
    expect(keys.filter(k => keyWord(k, 'es') === words(k) && !SAME.has(k))).toEqual([])
  })

  it('reads every shipped name in Spanish', () => {
    expect(values.filter(v => valueWord(v, 'es') === words(v) && !SAME.has(v))).toEqual([])
  })

  it('keeps the English page and a name someone wrote as they were', () => {
    for (const k of keys)
      expect(keyWord(k, 'en')).toBe(words(k))
    for (const v of values)
      expect(valueWord(v, 'en')).toBe(words(v))
    expect(valueWord('Wire, 10 AWG', 'es')).toBe('Wire, 10 AWG')
    expect(valueWord('Our own step', 'es')).toBe('Our own step')
    expect(keyWord('product_type', 'es')).toBe('Tipo de producto')
    expect(valueWord('swing_door', 'es')).toBe('Puerta abatible')
    expect(valueWord('Engineering', 'es')).toBe('Ingeniería')
    expect(valueWord('kit_cut', 'es')).toBe('Kit y corte a medida')
    // A catalog's item or part keeps its name even when it matches a shipped step or product name.
    expect(valueWord('Film', 'es', 'item')).toBe('Film')
    expect(valueWord('Other', 'es', 'part')).toBe('Other')
    expect(valueWord('Film', 'es', 'name')).toBe('Película')
  })

  it('reads the catalog\'s shipped part and item names in Spanish and keeps codes, gauges and typed names', () => {
    const named = Object.values(seed).flatMap((s: any) => (Array.isArray(s.value) ? s.value : []))
      .flatMap((row: any) => (['part', 'item'] as const).filter(f => typeof row?.[f] === 'string').map(f => [f, row[f]] as const))
    expect(named.length).toBe(18)
    expect(named.filter(([f, v]) => valueWord(v, 'es', f) === v)).toEqual([])
    for (const [f, v] of named)
      expect(valueWord(v, 'en', f)).toBe(v)
    expect(valueWord('Wire, 10 AWG', 'es', 'part')).toBe('Cable, 10 AWG')
    expect(valueWord('Ring terminal, 16-14 AWG, #8 stud', 'es', 'part')).toBe('Terminal de anillo, 16-14 AWG, perno #8')
    expect(valueWord('Tape', 'es', 'item')).toBe('Cinta')
    expect(valueWord('roll', 'es', 'unit')).toBe('Rollo')
    expect(valueWord('Our 10 AWG wire', 'es', 'part')).toBe('Our 10 AWG wire')
    expect(valueWord('RING-14-8', 'es', 'code')).toBe('RING-14-8')
    expect(valueWord('16-14 AWG', 'es', 'wire_range')).toBe('16-14 AWG')
    expect(valueWord('10', 'es', 'gauge')).toBe('10')
  })
})

// The reports' list of settings that differ prints a value and a key as this page's list does (ResultDetails,
// valueWord with the entry's last key, and keyWord for each key of its path), in Spanish and in English. The server
// can't run this file, so this test writes every answer the page gives into one JSON file, and
// backend/tests/test_words.py holds the server's rule to the same file: a change to either side fails one of the two
// tests until both agree. WRITE_VALUE_WORDS=1 rewrites the file from the page's rule.
const FIXTURE = fileURLToPath(new URL('../fixtures/setting-value-words-es.json', import.meta.url))
const es = JSON.parse(readFileSync(fileURLToPath(new URL('../../src/locales/es.json', import.meta.url)), 'utf8'))

function pairs(): [string | null, string][] {
  const out = new Map<string, [string | null, string]>()
  const add = (field: string | null, value: string) => out.set(JSON.stringify([field, value]), [field, value])
  // Every text in the seed file, under the last key of the path the change list gives it (lib/view.ts leafChanges).
  const walk = (v: unknown, field: string | null) => {
    if (Array.isArray(v)) {
      const keyed = v.length > 0 && v.every(r => r && typeof r === 'object' && 'id' in r)
      v.forEach((x, i) => walk(x, keyed ? String((x as { id: unknown }).id) : String(i + 1)))
    }
    else if (v && typeof v === 'object') {
      Object.entries(v).forEach(([k, x]) => walk(x, k))
    }
    else if (typeof v === 'string') {
      add(field, v)
    }
  }
  Object.values(seed).forEach((s: any) => walk(s.value, s.name))
  // Every shipped key, name and word the rule knows (the source, curve and method words, the steps, areas, product
  // types, stages, counts and catalog names), an entry added or removed ("-"), and names someone typed, each under
  // a catalog field, another field and none.
  const steps = Object.values(seed.methods.value).flatMap((m: any) => m.steps.flatMap((s: any) => [s.id, s.name]))
  const vocabulary = [
    ...Object.keys(es.source), ...Object.keys(es.result.curve), ...Object.keys(es.run.methods), ...steps,
    ...Object.keys(AREAS_ES), ...Object.keys(STEPS_ES), ...Object.keys(PRODUCTS_ES),
    ...Object.keys(seed.product_types.value), 'Point-to-point wiring', 'Formboard harness',
    'engineering', 'assembly', 'mounting', 'prep_pack', 'small', 'medium', 'long', 'ft', 'pc', 'roll', 'barrel',
    'stud', 'percent', 'labeling', 'cutting', 'engineering_per_cable_foot', 'wires', 'terminations', 'devices',
    'bundles', 'sub_bundles', 'jumpers', 'elevations', 'grounds', 'cable_ft', 'ties', 'job', 'unit',
    'Tape', 'Pallet', 'Wire, 10 AWG', '-', '', 'box', 'Crate', 'Blue tape 2 in', 'Our own step', 'my_step',
    'customer file', 'Mixed_Case', 'estimated count', 'derived (legacy)',
  ]
  for (const value of vocabulary) {
    for (const field of [null, 'name', 'unit', 'source', 'style', 'kind', 'minutes', 'id', 'standard', '1', 'item',
      'part', 'code', 'gauge', 'wire_range'])
      add(field, value)
  }
  const key = (row: unknown) => JSON.stringify(row)
  return [...out.values()].sort((a, b) => (key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : 0))
}

// Every key a changed entry's path can hold: the seed file's keys, the shipped keys and names the rule knows, the
// field names, and keys someone typed.
function keys(): string[] {
  const out = new Set<string>(collect().keys)
  const steps = Object.values(seed.methods.value).flatMap((m: any) => m.steps.map((s: any) => s.id))
  for (const key of [...steps, ...Object.keys(seed.product_types.value), ...Object.keys(es.run.methods),
    ...Object.keys(AREAS_ES), 'engineering', 'assembly', 'mounting', 'prep_pack', 'small', 'medium', 'long', 'product_type',
    'demand', 'headcount', 'labeling', 'cutting', 'crew', 'job_units', 'id', 'name', 'stage', 'driver', 'minutes', 'kind',
    'percent', 'base', 'part', 'code', 'gauge', 'unit', 'cost_per_unit', 'size', 'style', 'wire_range', 'item',
    'quantity_per_unit', 'applies_to', 'enabled_by', 'source', 'steps', 'my_step', 'Our cell', 'Mixed_Case', '1', '12', ''])
    out.add(key)
  return [...out].sort()
}

describe('the reports\' words for a changed setting\'s value and path', () => {
  it('are the page\'s words, kept in one file the server\'s test reads', () => {
    const rows = pairs().map(([field, value]) => [field, value, valueWord(value, 'es', field ?? undefined)])
    const english = pairs().map(([field, value]) => [field, value, valueWord(value, 'en', field ?? undefined)])
    const named = keys().map(key => [key, keyWord(key, 'es'), keyWord(key, 'en')])
    expect(rows.length).toBeGreaterThan(2000)
    const list = (r: unknown[][]) => r.map(x => `  ${JSON.stringify(x)}`).join(',\n')
    const text = `{"pairs": [\n${list(rows)}\n],\n"pairs_en": [\n${list(english)}\n],\n"keys": [\n${list(named)}\n]}\n`
    if (process.env.WRITE_VALUE_WORDS === '1')
      writeFileSync(FIXTURE, text)
    expect(readFileSync(FIXTURE, 'utf8')).toBe(text)
    // The words the review named, as the page prints them.
    const word = (field: string | null, value: string) => rows.find(r => r[0] === field && r[1] === value)![2]
    expect(word('style', 'stud')).toBe('Perno')
    expect(word('style', 'barrel')).toBe('Barril')
    expect(word('kind', 'percent')).toBe('Porcentaje')
    expect(word('source', 'table')).toBe('Tabla')
    expect(word('labeling', 'customer_file')).toBe('Archivo del cliente')
    expect(word('minutes', 'labeling')).toBe('Minutos por método de etiquetado')
    expect(word('1', 'crate')).toBe('Huacal')
    expect(word('unit', 'roll')).toBe('Rollo')
    expect(word('item', 'Crate')).toBe('Crate')
    // The English page: a code-style key as plain words, a catalog field as typed.
    const en = (field: string | null, value: string) => english.find(r => r[0] === field && r[1] === value)![2]
    expect(en('unit', 'roll')).toBe('Roll')
    expect(en('standard', 'formboard')).toBe('Formboard')
    expect(en('item', 'Tape')).toBe('Tape')
    expect(named.find(r => r[0] === 'buzz_test')).toEqual(['buzz_test', 'Prueba de continuidad', 'Buzz test'])
    expect(named.find(r => r[0] === 'my_step')).toEqual(['my_step', 'My step', 'My step'])
  })
})

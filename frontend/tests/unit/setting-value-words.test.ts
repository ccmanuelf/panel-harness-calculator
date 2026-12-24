// @vitest-environment node
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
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

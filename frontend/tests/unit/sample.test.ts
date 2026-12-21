// @vitest-environment node
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

const read = (path: string) => readFileSync(fileURLToPath(new URL(`../../${path}`, import.meta.url)), 'utf8')

describe('the sample', () => {
  it('is the same wire list the README and the backend tests use', () => {
    expect(read('src/sample/sample-control-cabinet.csv')).toBe(read('../examples/sample-control-cabinet.csv'))
  })

  it('names its source in general words and, once changed, says the settings adapt to the shop', () => {
    expect(en.calc.sample.label).toBe('Sample: a 500-wire control cabinet.')
    expect(en.sample.source).toContain('Based on a published industry study of control cabinet manufacturing')
    expect(es.sample.source).toContain('Basada en un estudio industrial publicado sobre la fabricación de gabinetes de control')
    for (const note of [en.sample.source, es.sample.source]) {
      expect(note).not.toMatch(/https?:|\b(19|20)\d\d\b|et al|Universit|Institut/)
    }
    // The sample's wire-handling minutes were checked against another published source (owner, Dec 21).
    expect(en.sample.source).toContain('and checked against other published examples.')
    expect(es.sample.source).toContain('y comparada con otros ejemplos publicados.')
    expect(en.calc.sample.own).toBe('The system is configurable to be adapted to your custom requirements and shop conditions.')
    expect(es.calc.sample.own).toBe('El sistema se puede configurar para adaptarse a sus propios requisitos y a las condiciones de su taller.')
  })
})

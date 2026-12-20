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
    expect(en.sample.source).toContain('a published study of control cabinet manufacturing')
    expect(en.sample.source).not.toMatch(/https?:|\b(19|20)\d\d\b|et al|University|Institut/)
    expect(en.calc.sample.own).toBe('The system is configurable to be adapted to your custom requirements and shop conditions.')
    expect(es.calc.sample.own).toBe('El sistema se puede configurar para adaptarse a sus propios requisitos y a las condiciones de su taller.')
  })
})

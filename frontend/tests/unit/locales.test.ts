import { describe, expect, it } from 'vitest'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

function flatten(messages: object, prefix = ''): Record<string, string> {
  return Object.entries(messages).reduce<Record<string, string>>((all, [key, value]) => {
    const path = prefix ? `${prefix}.${key}` : key
    return typeof value === 'string' ? { ...all, [path]: value } : { ...all, ...flatten(value, path) }
  }, {})
}

describe('the language files', () => {
  it('hold the same keys, so no text falls back to English', () => {
    expect(Object.keys(flatten(es)).sort()).toEqual(Object.keys(flatten(en)).sort())
  })

  it('leave no text empty', () => {
    for (const messages of [en, es])
      expect(Object.values(flatten(messages)).filter(text => !text.trim())).toEqual([])
  })
})

describe('the words people read', () => {
  it('speak to the reader as usted in Spanish', () => {
    const text = Object.values(flatten(es)).join(' ')
    expect(text).not.toMatch(/\b(tú|tus|puedes|quieres|tienes|haz|eres|estás)\b/i)
  })

  it('name the roles in words, not as code', () => {
    for (const messages of [en, es]) {
      for (const role of Object.values((messages as any).calc.role).filter(v => typeof v === 'string'))
        expect(role).not.toMatch(/^PowerUser$/)
    }
    expect(es.calc.role.poweruser).toBe('Usuario avanzado')
    expect(es.calc.role.admin).toBe('Administrador')
  })

  it('end the page with the author and the industry alone, no licences (those are in the README\'s credits)', () => {
    expect(en.app.footer).toBe('Made by Manuel Campos for the manufacturing industry')
    expect(es.app.footer).toBe('Hecho por Manuel Campos para la industria manufacturera')
  })

  it('say "Run on this computer" where a solo run would show a name', () => {
    expect(en.saved.solo).toBe('Run on this computer')
    expect(es.saved.solo).toBe('calculado en esta computadora')
  })
})

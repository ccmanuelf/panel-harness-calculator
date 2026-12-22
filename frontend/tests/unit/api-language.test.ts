import { afterEach, describe, expect, it, vi } from 'vitest'
import { api, ApiError } from '@/api'
import { language } from '@/i18n'

// Every call names the page's language, so the server writes its refusals in it; a refusal the page acts on comes
// with a code, so the page never has to read the words.
describe('the page and the server speak the page\'s language', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    language.value = 'en'
  })

  function answer(status: number, body: unknown, headers: Record<string, string> = {}) {
    const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(body), {
      status,
      headers: { 'content-type': 'application/json', ...headers },
    }))
    vi.stubGlobal('fetch', fetch)
    return fetch
  }

  it('sends the page\'s language with every call', async () => {
    language.value = 'es'
    const fetch = answer(200, { status: 'ok' })
    await api.me().catch(() => undefined)
    expect(fetch.mock.calls[0]![1].headers['X-Page-Language']).toBe('es')
  })

  it('reads the stop\'s code from the server, whatever the words', async () => {
    language.value = 'es'
    answer(422, { detail: 'Falta el método para el tipo de producto Tablero estándar.' }, { 'X-Problem': 'method-not-set' })
    const error = await api.me().catch(e => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error.problem).toBe('method-not-set')
    expect(error.problems).toEqual(['Falta el método para el tipo de producto Tablero estándar.'])
  })

  it('names a failure the server left unexplained in the page\'s language', async () => {
    language.value = 'es'
    answer(500, {})
    const error = await api.me().catch(e => e)
    expect(error.problem).toBeNull()
    expect(error.problems).toEqual(['La solicitud falló (500)'])
  })
})

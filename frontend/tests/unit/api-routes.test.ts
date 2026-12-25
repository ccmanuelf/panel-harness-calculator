// @vitest-environment node
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'

// Both sides of the wire, read from their source: every route the backend serves has a caller in src/api.ts, and
// every call the page makes reaches a route that exists (no orphans). backend/tests/test_app.py pins the backend's
// list from its side.
const read = (path: string) => readFileSync(fileURLToPath(new URL(`../../${path}`, import.meta.url)), 'utf8')
const shape = (path: string) => path.replace(/\{[^}]+\}|\$\{[^}]+\}/g, '{}')

function backendRoutes() {
  const main = [...read('../backend/app/main.py').matchAll(/@app\.(get|post|put|patch|delete)\("(\/api[^"]+)"/g)]
  const api = [...read('../backend/app/api.py').matchAll(/@api\.(get|post|put|patch|delete)\("([^"]+)"/g)]
    .map(([a, m, p]) => [a, m, `/api${p}`] as const)
  return [...main, ...api].map(([, method, path]) => `${method!.toUpperCase()} ${shape(path!)}`)
}

function pageCalls() {
  const source = read('src/api.ts')
  const calls = [...source.matchAll(/call<[^>]*>\('([A-Z]+)', [`']([^`'?]+)/g)].map(([, m, p]) => `${m} ${shape(p!)}`)
  // An export is fetched by download(), with the sign-in header, not by call().
  const exports = [...source.matchAll(/`(\/api\/results\/[^`?]+\/export\/[^`?]+)\?/g)].map(([, p]) => `GET ${shape(p!)}`)
  return [...calls, ...exports]
}

describe('the page and the backend agree on the routes', () => {
  it('reads a route list from each side', () => {
    expect(backendRoutes().length).toBe(18)
    expect(new Set(pageCalls()).size).toBe(18)
  })

  it('every backend route has its caller in the page, and every call reaches a route', () => {
    expect([...new Set(pageCalls())].sort()).toEqual([...new Set(backendRoutes())].sort())
  })
})

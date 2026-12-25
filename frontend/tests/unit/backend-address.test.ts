// @vitest-environment node
import { readFileSync } from 'node:fs'
import { expect, it } from 'vitest'
import playwrightConfig from '../../playwright.config'
import { readPorts } from '../../ports.js'
import viteConfig from '../../vite.config'

const ports = readPorts()

it('the dev proxy and the browser tests reach the backend on BACKEND_PORT, started the way the README starts it', () => {
  type Server = { url: string, command: string, reuseExistingServer: boolean, env: Record<string, string> }
  const [main] = playwrightConfig.webServer as Server[] as [Server]
  const { url, command, reuseExistingServer } = main
  const addresses = {
    proxy: new URL(viteConfig.server?.proxy?.['/api'] as string),
    waitedOn: new URL(url),
    baseURL: new URL(playwrightConfig.use?.baseURL as string),
  }

  expect(command).toBe('npm run build && npm run backend')
  // A backend already on the port would serve an old build to the tests: the run must stop instead (README › Test).
  expect(reuseExistingServer).toBe(false)
  for (const [name, address] of Object.entries(addresses))
    expect(`${address.hostname}:${address.port}`, name).toBe(`127.0.0.1:${ports.backend}`)
  // The demo is pinned off there, whatever the shell exports.
  expect(main.env.CALCULATOR_DEMO).toBe('')
})

it('the public demo\'s browser tests reach a second backend with the demo on, on the next port', () => {
  type Server = { url: string, command: string, reuseExistingServer: boolean, env: Record<string, string> }
  const demo = (playwrightConfig.webServer as Server[])[1]!
  const project = playwrightConfig.projects?.find(p => p.name === 'public demo')
  expect(demo.command).toBe('npm run backend')
  expect(demo.reuseExistingServer).toBe(false)
  expect(demo.env.CALCULATOR_DEMO).toBe('1')
  expect(demo.env.BACKEND_PORT).toBe(String(ports.backend + 1))
  for (const address of [new URL(demo.url), new URL(project?.use?.baseURL as string)])
    expect(`${address.hostname}:${address.port}`).toBe(`127.0.0.1:${ports.backend + 1}`)
})

it('npm run dev serves the page on FRONTEND_PORT, and stops rather than move to another port', () => {
  expect(viteConfig.server?.port).toBe(ports.frontend)
  expect(viteConfig.server?.strictPort).toBe(true)
})

it('neither config writes a port number: both take it from ports.js', () => {
  for (const config of ['vite.config.ts', 'playwright.config.ts']) {
    const text = readFileSync(new URL(`../../${config}`, import.meta.url), 'utf8')
    expect(text, config).not.toMatch(/(127\.0\.0\.1|localhost):\d|--port\s+\d|\bport:\s*\d|\b(8000|5173)\b/)
  }
})

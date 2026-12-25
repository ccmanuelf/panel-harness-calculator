import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { defineConfig } from '@playwright/test'
import { readPorts } from './ports.js'

// Each run starts from an empty store, so saved results from an earlier run never change what a test sees.
const store = join(tmpdir(), `panel-harness-e2e-${process.pid}-${Date.now()}.db`)
const demoStore = join(tmpdir(), `panel-harness-e2e-demo-${process.pid}-${Date.now()}.db`)

const { backend: port } = readPorts()
const backend = `http://127.0.0.1:${port}`
// The public demo (CALCULATOR_DEMO=1) runs as a second backend on the next port, with a store of its own.
const demoPort = port + 1
const demo = `http://127.0.0.1:${demoPort}`

export default defineConfig({
  testDir: 'tests/e2e',
  reporter: 'list',
  use: {
    baseURL: backend,
    viewport: { width: 1280, height: 800 },
  },
  projects: [
    { name: 'browser', testIgnore: [/fresh-install\.spec\.ts$/, /public-demo\.spec\.ts$/] },
    // A fresh install clears the method every other test relies on, so it runs after them, alone.
    { name: 'fresh install', testMatch: /fresh-install\.spec\.ts$/, dependencies: ['browser'] },
    { name: 'public demo', testMatch: /public-demo\.spec\.ts$/, use: { baseURL: demo } },
  ],
  // Started in this order, each waited for: the demo reuses the build the first one makes.
  webServer: [
    {
      // The real backend serving the real build, started the way the README starts it, with the demo pinned off. It
      // needs backend/.venv: see the README.
      command: 'npm run build && npm run backend',
      env: { ...process.env as Record<string, string>, CALCULATOR_DATABASE_URL: `sqlite:///${store}`, CALCULATOR_DEMO: '' },
      url: `${backend}/api/health`,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      // The same build and backend with the public demo on (README › Public demo), on its own port and store.
      command: 'npm run backend',
      env: { ...process.env as Record<string, string>, BACKEND_PORT: String(demoPort), CALCULATOR_DATABASE_URL: `sqlite:///${demoStore}`, CALCULATOR_DEMO: '1', CALCULATOR_ALLOWED_HOSTS: '' },
      url: `${demo}/api/health`,
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
})

import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { defineConfig } from '@playwright/test'
import { readPorts } from './ports.js'

// Each run starts from an empty store, so saved results from an earlier run never change what a test sees.
const store = join(tmpdir(), `panel-harness-e2e-${process.pid}-${Date.now()}.db`)

const backend = `http://127.0.0.1:${readPorts().backend}`

export default defineConfig({
  testDir: 'tests/e2e',
  reporter: 'list',
  use: {
    baseURL: backend,
    viewport: { width: 1280, height: 800 },
  },
  webServer: {
    // The real backend serving the real build, started the way the README starts it. It needs backend/.venv: see the
    // README.
    command: 'npm run build && npm run backend',
    env: { ...process.env as Record<string, string>, CALCULATOR_DATABASE_URL: `sqlite:///${store}` },
    url: `${backend}/api/health`,
    reuseExistingServer: false,
    timeout: 120_000,
  },
})

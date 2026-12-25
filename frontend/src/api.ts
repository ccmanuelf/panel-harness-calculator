// The one caller of every backend route. tests/unit/api-routes.test.ts checks this file against the backend's list,
// so a route nobody calls, or a call to a route that does not exist, fails the build. In team mode the sign-in token
// is kept for this browser tab only and sent as a Bearer header.

import { i18n, language } from '@/i18n'
import type { WireTableAnswer } from '@/lib/wiregrid'
import { areaName } from '@/lib/names'

export type Role = 'Reader' | 'Creator' | 'PowerUser' | 'Admin'
export type Units = 'us' | 'metric'
export type Lang = 'en' | 'es'
export type ExportKind = 'csv' | 'xlsx' | 'pdf' | 'json'

export interface Me {
  mode: 'solo' | 'team'
  signed_in: boolean
  name?: string
  role?: Role
  configurator?: boolean
  can_run?: boolean
  can_manage?: boolean
  // The public demo (CALCULATOR_DEMO=1): each browser its own visitor, no accounts, shared settings read-only.
  demo?: boolean
  app_version: string
}

export interface Setting {
  name: string
  unit?: string
  value: any
  source: string
  note?: string
  estimate?: boolean
  cost?: boolean
}

export interface Difference {
  key: string
  name: string
  unit: string
  default: unknown
  value: unknown
  one_run: boolean
  /** The sample's own method (the owner, Dec 23): a one-run change of the sample's, set for this product type only. */
  scope?: 'sample'
  sample_key?: string
}

export interface SettingsAnswer {
  version: { id: number, created_at: string, created_by: string, note: string }
  settings: Record<string, Setting>
  differs_from_default: Difference[]
  editable: boolean
  source_tags: string[]
  roles: Role[]
  current_year: number
}

export interface SettingsVersion { id: number, created_at: string, created_by: string, note: string }

export interface Driver { value: number, source: string, note: string }

export interface Line {
  step_id: string
  step: string
  stage: string
  area: string
  source: string
  kind: string
  driver: string
  base?: string[]
  count: number
  minutes_per_occurrence: number
  standard_minutes: number
  minutes: number
  hours: number
  one_time?: boolean
  job_minutes?: number
  crew_percent?: number
  rate?: number
  cost?: number
}

export interface Area {
  area: string
  minutes: number
  standard_hours: number
  hours_per_unit: number
  hours_per_week: number
  hours_per_week_source: string
  headcount: number | null
  headcount_needed: number | null
  units_per_week: number | null
  units_per_hour: number | null
  efficiency: number
  rate?: number
  cost?: number
}

export interface Material {
  kind: string
  item: string
  unit: string
  quantity: number
  per_week: number | null
  waste_percent?: number
  source: string
  note?: string
  code?: string
  gauge?: string
  cost_per_unit?: number
  cost?: number
}

export interface Warning { row: number | null, message: string }

export interface DefaultUsed { key: string, value: number | string, unit: string }

export interface Result {
  mode: 'corrected' | 'legacy'
  method: string
  product_type: string
  demand: number
  plan_year: number
  labeling: string
  cutting: string
  crew: 'learning' | 'experienced'
  job_units: number
  crew_percent: number | null
  engineering_job_minutes: number
  allowance_percent: number
  drivers: Record<string, Driver>
  lines: Line[]
  minutes_by_stage: Record<string, number>
  areas: Area[]
  limit_area: string | null
  ramp: { week: number, efficiency: number, areas: Record<string, { hours_per_unit: number, units_per_week: number | null, headcount_needed: number | null }> }[]
  ramp_settings: { target_percent: number, weeks: number, curve: string }
  area_map: Record<string, string>
  material: Material[]
  total_minutes: number
  total_hours: number
  total_cost?: number
  warnings: Warning[]
  ignored_rows: { row: number, to_row?: number, reason: string }[]
  legacy_differences: { item: string, legacy: unknown, corrected: unknown, rule: string }[]
  defaults_used: DefaultUsed[]
  product?: string
  description?: string
}

export interface FormulaPart { type: 'text' | 'name' | 'number', text: string }
export interface MathFormula { code: string, formula: FormulaPart[], values: FormulaPart[], unit: string, value: number, decimals: number | null, exact: number }
export interface MathStepView { key: string, title: string, ref: string, result: string, formulas: MathFormula[] }

export interface SavedView {
  // null for a live preview, which is worked out but never saved
  id: number | null
  name: string
  created_at: string | null
  created_by: string
  settings_version: number
  inputs: Record<string, any>
  one_run_changes: Record<string, unknown>
  differs_from_default: Difference[]
  result: Result
  app_version: string
  math: MathStepView[]
}

export interface SavedSummary {
  id: number
  name: string
  created_at: string
  created_by: string
  settings_version: number
  product_type: string | null
  mode: string
  limit_area: string | null
  total_hours: number
  one_run_changes: boolean
  total_cost?: number
}

export interface Account { id: number, username: string, role: Role, active: boolean }

export interface WireList { format: 'text' | 'xlsx', content: string, filename: string }

export type LastInputs = Partial<RunInputs>

export interface RunInputs {
  name: string
  product: string
  description: string
  product_type: string | null
  demand: number | null
  plan_year: number | null
  headcount: Record<string, number | null>
  estimated_elevations: number | null
  estimated_jumpers: number | null
  labeling: string | null
  cutting: string | null
  crew: 'learning' | 'experienced' | null
  job_units: number | null
  length_unit: 'ft' | 'm'
  wire_list: WireList
  overrides: Record<string, unknown>
  /** Sent only while the order is the untouched sample, which carries its own method (lib/run.ts SAMPLE_METHOD). */
  sample?: true
}

// `problem` is a short code the server adds to a refusal the page acts on (such as "method-not-set"), since the
// words come in the page's language.
export class ApiError extends Error {
  constructor(readonly status: number, readonly problems: string[], readonly problem: string | null = null) {
    super(problems.join('; '))
  }
}

const TOKEN_KEY = 'panel-harness-calculator.token'

export function savedToken(): string | null {
  try {
    return sessionStorage.getItem(TOKEN_KEY)
  }
  catch {
    return null
  }
}

export function saveToken(token: string | null) {
  try {
    if (token)
      sessionStorage.setItem(TOKEN_KEY, token)
    else
      sessionStorage.removeItem(TOKEN_KEY)
  }
  catch {
    // Storage can be blocked; the person then signs in again after a reload.
  }
}

// A sign-in that ran out, or that an Admin ended, answers 401: the token is dropped and the page shows sign-in again.
let signedOut: (() => void) | null = null
export function whenSignedOut(handler: () => void) {
  signedOut = handler
}

function headers(json: boolean): Record<string, string> {
  const out: Record<string, string> = {}
  const token = savedToken()
  if (token)
    out.Authorization = `Bearer ${token}`
  if (json)
    out['Content-Type'] = 'application/json'
  // A refusal the app writes reads in the page's language (backend/app/words.py), and so do the field checks.
  out['X-Page-Language'] = language.value
  return out
}

// A field problem's place in the page's words (Demand, units a week › …) instead of the request's own keys: a field, a
// setting or an area by its name; a key someone wrote, or a row number, as it is.
export function fieldPlace(loc: unknown[]): string {
  const { t, te } = i18n.global
  return loc.slice(1).map((part) => {
    const p = String(part)
    if (te(`words.field.${p}`))
      return t(`words.field.${p}`)
    if (te(`words.setting.${p}.name`))
      return t(`words.setting.${p}.name`)
    return areaName(p, language.value)
  }).join(' › ')
}

// FastAPI sends a refusal as { detail: "..." }, or as a list of field problems when a value has the wrong shape.
function problemsOf(body: any, status: number): string[] {
  const detail = body?.detail
  if (typeof detail === 'string')
    return [detail]
  if (Array.isArray(detail))
    return detail.map((d: any) => (typeof d === 'string' ? d : `${fieldPlace(d.loc ?? [])}: ${d.msg}`))
  return [i18n.global.t('errors.requestFailed', { status })]
}

async function failed(response: Response): Promise<never> {
  let parsed: unknown = null
  try {
    parsed = await response.json()
  }
  catch {
    // Not JSON: the message falls back to the status.
  }
  if (response.status === 401 && savedToken()) {
    saveToken(null)
    signedOut?.()
  }
  throw new ApiError(response.status, problemsOf(parsed, response.status), response.headers?.get('X-Problem') ?? null)
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method,
    headers: headers(body !== undefined),
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok)
    return failed(response)
  if (response.status === 204)
    return undefined as T
  return (await response.json()) as T
}

const query = (params: Record<string, string>) => new URLSearchParams(params).toString()

// An export comes back as a file, fetched with the sign-in header and saved under the name the server gives.
async function download(path: string) {
  const response = await fetch(path, { headers: headers(false) })
  if (!response.ok)
    return failed(response)
  const blob = await response.blob()
  const disposition = response.headers.get('Content-Disposition') ?? ''
  const name = /filename="?([^";]+)"?/.exec(disposition)?.[1] ?? 'export'
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = name
  document.body.append(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export const api = {
  health: () => call<{ status: string }>('GET', '/api/health'),
  me: () => call<Me>('GET', '/api/me'),
  signIn: async (username: string, password: string) => {
    const answer = await call<{ token: string }>('POST', '/api/sign-in', { username, password })
    saveToken(answer.token)
  },
  signOut: async () => {
    try {
      await call<void>('POST', '/api/sign-out')
    }
    finally {
      saveToken(null)
    }
  },
  setMode: async (mode: 'solo' | 'team', first?: { username: string, password: string }) => {
    const answer = await call<{ mode: string, token: string | null }>('POST', '/api/mode', { mode, ...first })
    saveToken(answer.token)
  },
  settings: () => call<SettingsAnswer>('GET', '/api/settings'),
  versions: () => call<SettingsVersion[]>('GET', '/api/settings/versions'),
  // lang: the language the backend writes a refusal in (a value the setting can't take).
  saveSettings: (changes: Record<string, { value: unknown, source?: string, note?: string }>, note: string, lang: Lang = 'en') =>
    call<{ version: number }>('PUT', `/api/settings?${query({ lang })}`, { changes, note }),
  // The live answer while the person types: worked out, never saved.
  preview: (inputs: RunInputs, lang: Lang, units: Units) =>
    call<SavedView>('POST', `/api/preview?${query({ lang, units })}`, inputs),
  // The wire list as the grid shows it: every row's cells, read as a run reads them, and the cells to check.
  wireList: (list: { format: 'text' | 'xlsx', content: string }) =>
    call<WireTableAnswer>('POST', '/api/wire-list', { format: list.format, content: list.content }),
  run: (inputs: RunInputs, lang: Lang, units: Units) =>
    call<SavedView>('POST', `/api/runs?${query({ lang, units })}`, inputs),
  results: () => call<SavedSummary[]>('GET', '/api/results'),
  result: (id: number, lang: Lang, units: Units) => call<SavedView>('GET', `/api/results/${id}?${query({ lang, units })}`),
  // tz: the reader's time zone, so the PDF and XLSX print the saved time as the page shows it.
  exportPath: (id: number, kind: ExportKind, units: Units, lang: Lang, tz = '') =>
    `/api/results/${id}/export/${kind}?${query({ units, lang, ...(tz ? { tz } : {}) })}`,
  download,
  lastInputs: () => call<LastInputs>('GET', '/api/last-inputs'),
  users: () => call<Account[]>('GET', '/api/users'),
  addUser: (username: string, password: string, role: Role) => call<Account>('POST', '/api/users', { username, password, role }),
  changeUser: (id: number, change: { role?: Role, active?: boolean, password?: string }) =>
    call<Account>('PATCH', `/api/users/${id}`, change),
}

const RANK: Record<Role, number> = { Reader: 0, Creator: 1, PowerUser: 2, Admin: 3 }
export function atLeast(role: Role | null | undefined, needed: Role) {
  return role != null && RANK[role] >= RANK[needed]
}

/** A file read as base64, without the "data:...;base64," prefix the browser puts in front. */
export function readAsBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result).replace(/^data:[^,]*,/, ''))
    reader.onerror = () => reject(reader.error)
    reader.readAsDataURL(file)
  })
}

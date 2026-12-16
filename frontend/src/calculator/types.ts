// The shapes the API sends back. Cost fields are absent for a Reader or Creator: the server removes them.
export type Role = 'Reader' | 'Creator' | 'PowerUser' | 'Admin'

export interface Me {
  mode: 'solo' | 'team'
  signed_in: boolean
  name?: string
  role?: Role
  app_version: string
}

export interface Setting {
  name: string
  unit?: string
  value: unknown
  source: string
  note?: string
  estimate?: boolean
  cost?: boolean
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

export interface Difference {
  key: string
  name: string
  unit: string
  default: unknown
  value: unknown
  one_run: boolean
}

export interface Driver { value: number, source: string, note: string }

export interface Line {
  step_id: string
  step: string
  stage: string
  area: string
  source: string
  driver: string
  count: number
  minutes_per_occurrence: number
  standard_minutes: number
  minutes: number
  hours: number
  rate?: number
  cost?: number
}

export interface Area {
  area: string
  minutes: number
  hours_per_unit: number
  hours_per_week: number
  hours_per_week_source: string
  headcount: number | null
  headcount_needed: number | null
  units_per_week: number | null
  units_per_hour: number | null
  efficiency: number
  cost?: number
}

export interface Material {
  kind: string
  item: string
  unit: string
  quantity: number
  per_week: number | null
  source: string
  note: string
  code?: string
  gauge?: string
  route_ft?: number
  cost_per_unit?: number
  cost?: number
}

export interface Warning { row?: number, message: string }

export interface Result {
  mode: 'corrected' | 'legacy'
  method: string
  product_type: string
  demand: number | null
  plan_year: number
  drivers: Record<string, Driver>
  lines: Line[]
  minutes_by_stage: Record<string, number>
  areas: Area[]
  limit_area: string | null
  ramp: { week: number, efficiency: number, areas: Record<string, { hours_per_unit: number, units_per_week: number | null, headcount_needed: number | null }> }[]
  material: Material[]
  total_minutes: number
  total_hours: number
  total_cost?: number
  warnings: (string | Warning)[]
  ignored_rows: { row: number, to_row?: number, reason: string }[]
  legacy_differences: { item: string, legacy: unknown, corrected: unknown, rule: string }[]
}

export interface SavedView {
  id: number
  name: string
  created_at: string
  created_by: string
  settings_version: number
  inputs: Record<string, unknown>
  one_run_changes: Record<string, unknown>
  differs_from_default: Difference[]
  result: Result
  app_version: string
}

export interface SavedSummary {
  id: number
  name: string
  created_at: string
  created_by: string
  settings_version: number
  product_type: string
  total_hours: number
  limit_area: string | null
  total_cost?: number
}

export interface Account { id: number, username: string, role: Role, active: boolean }

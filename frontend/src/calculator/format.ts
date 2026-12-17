// Display only. The server keeps every value unrounded; these helpers decide how many digits a person sees.
export const FEET_TO_METERS = 0.3048

export function num(value: number | null | undefined, digits = 2): string {
  if (value == null || !Number.isFinite(value))
    return ''
  return Number(value.toFixed(digits)).toLocaleString('en-US', { maximumFractionDigits: digits })
}

export function money(value: number | null | undefined): string {
  return value == null ? '' : `$${num(value, 2)}`
}

export function when(iso: string): string {
  const date = new Date(iso.endsWith('Z') || iso.includes('+') ? iso : `${iso}Z`)
  return Number.isNaN(date.getTime()) ? iso : date.toLocaleString()
}

// A wire length kept in feet, shown in the unit picked.
export function length(feet: number | null | undefined, unit: 'ft' | 'm'): number | null {
  if (feet == null)
    return null
  return unit === 'm' ? feet * FEET_TO_METERS : feet
}

// A setting's value in one line, for the settings table.
export function compact(value: unknown): string {
  if (value === null)
    return '—'
  if (typeof value === 'object')
    return JSON.stringify(value)
  return String(value)
}

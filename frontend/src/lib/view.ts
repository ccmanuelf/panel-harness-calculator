import type { SavedView } from '@/api'

// The figures the page leads with come from the math view, so the answer, the tiles and the math always show the
// same number: each formula carries its full-precision value, rounded only when it is shown.
export function mathValue(view: SavedView | null, code: string): number | null {
  for (const step of view?.math ?? []) {
    for (const f of step.formulas) {
      if (f.code === code)
        return f.value
    }
  }
  return null
}

/** The sum of every formula whose code starts with the prefix (e.g. the tie wraps of each size). */
export function mathSum(view: SavedView | null, prefix: string): number | null {
  let total: number | null = null
  for (const step of view?.math ?? []) {
    for (const f of step.formulas) {
      if (f.code.startsWith(prefix))
        total = (total ?? 0) + f.value
    }
  }
  return total
}

/** The count vue-i18n picks a plural by: 1 reads as one, every other number (0.2, 2, 29.81) as many. */
export const pluralOf = (value: number | null | undefined) => (value === 1 ? 1 : 2)

/**
 * One row per entry that changed inside a setting, named by its path ("Method tables › Formboard › Steps › Buzz test ›
 * Minutes"), so a table setting lists what moved instead of the whole table twice. Rows of a list are matched by
 * their id where they have one. The same rule as the reports (backend/app/exports.py leaf_changes).
 */
export function leafChanges(name: string, before: unknown, after: unknown): { name: string, before: unknown, after: unknown }[] {
  const isMap = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)
  if (isMap(before) && isMap(after)) {
    const keys = [...Object.keys(before), ...Object.keys(after).filter(k => !(k in before))]
    return keys.flatMap(k => leafChanges(`${name} › ${k}`, k in before ? before[k] : '-', k in after ? after[k] : '-'))
  }
  if (Array.isArray(before) && Array.isArray(after)) {
    const keyed = (rows: unknown[]) => Object.fromEntries(rows.every(r => isMap(r) && 'id' in r)
      ? rows.map(r => [String((r as Record<string, unknown>).id), r])
      : rows.map((r, i) => [String(i + 1), r]))
    return leafChanges(name, keyed(before), keyed(after))
  }
  return JSON.stringify(before) === JSON.stringify(after) ? [] : [{ name, before, after }]
}

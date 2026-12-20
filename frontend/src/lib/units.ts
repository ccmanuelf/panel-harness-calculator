// What a result looks like in the chosen units, and how a number is shown. The engine works in feet for wire; only
// what is shown is rounded, and it is rounded the way the backend and a spreadsheet round, so the page, the math,
// the PDF and a recalculated XLSX agree to the last digit shown.

export type Units = 'us' | 'metric'

export const METERS_PER_FOOT = 0.3048

/** A wire length kept in feet, in the chosen units. */
export function lengthOf(feet: number, units: Units) {
  return units === 'metric' ? { value: feet * METERS_PER_FOOT, unit: 'm' } : { value: feet, unit: 'ft' }
}

/** The length unit a person types and reads in. */
export const lengthUnit = (units: Units) => (units === 'metric' ? 'm' : 'ft')

/**
 * Rounded the way a spreadsheet rounds: the value is first read to 15 significant digits, then halves go away from
 * zero. So 78.70485 worked out as 78.70484999999999 here and 78.70485000000001 elsewhere shows 78.7049 in both.
 * The same rule as backend/app/mathview.py rounded().
 */
export function rounded(value: number, decimals: number): number {
  if (!Number.isFinite(value))
    return value
  const read = Number(value.toPrecision(15))
  const sign = read < 0 ? -1 : 1
  const digits = Math.abs(read).toPrecision(15)
  // Shift the decimal point by text, not by multiplying, so no new binary error comes in.
  const [mantissa, exp = '0'] = Number(digits).toExponential(20).split('e')
  const shifted = Number(`${mantissa}e${Number(exp) + decimals}`)
  const whole = Math.floor(Number(shifted.toPrecision(15)) + 0.5)
  return sign * Number(`${whole}e${-decimals}`)
}

/** A number with a fixed count of decimals, in the reader's language. */
export function shown(value: number | null | undefined, decimals: number, lang: string) {
  if (value == null || !Number.isFinite(value))
    return '—'
  return new Intl.NumberFormat(lang === 'es' ? 'es-MX' : 'en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(rounded(value, decimals))
}

/** A number as people read it: at most `most` decimals, trailing zeros dropped, never a float's raw tail. */
export function plain(value: number | null | undefined, lang: string, most = 4) {
  if (value == null || !Number.isFinite(value))
    return '—'
  return new Intl.NumberFormat(lang === 'es' ? 'es-MX' : 'en-US', { maximumFractionDigits: most }).format(rounded(value, most))
}

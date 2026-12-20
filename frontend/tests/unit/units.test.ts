import { describe, expect, it } from 'vitest'
import { lengthOf, plain, rounded, shown } from '@/lib/units'

// The page rounds the way the backend and a spreadsheet do (backend/app/mathview.py rounded()), so a figure reads the
// same on the page, in the math, in the PDF and in a recalculated XLSX.
describe('rounding as shown', () => {
  it('reads the value at 15 significant digits, then takes halves away from zero', () => {
    expect(rounded(78.70484999999999, 4)).toBe(78.7049)
    expect(rounded(78.70485000000001, 4)).toBe(78.7049)
    expect(rounded(22.985000000000003, 2)).toBe(22.99)
    expect(rounded(1.005, 2)).toBe(1.01)
    expect(rounded(-1.5, 0)).toBe(-2)
    expect(rounded(29.80756586157016, 2)).toBe(29.81)
  })

  it('shows a fixed count of decimals in the reader\'s language, never a float\'s tail', () => {
    expect(shown(0.1 + 0.2, 2, 'en')).toBe('0.30')
    expect(shown(1234.5, 2, 'en')).toBe('1,234.50')
    expect(shown(1234.5, 2, 'es')).toBe('1,234.50')
    expect(shown(null, 2, 'en')).toBe('—')
    expect(plain(9.350000000000001, 'en')).toBe('9.35')
    expect(plain(2, 'en')).toBe('2')
  })

  it('shows wire kept in feet in meters when the metric switch is on', () => {
    expect(lengthOf(10, 'metric').unit).toBe('m')
    expect(lengthOf(10, 'metric').value).toBeCloseTo(3.048, 12)
    expect(lengthOf(10, 'us')).toEqual({ value: 10, unit: 'ft' })
  })
})

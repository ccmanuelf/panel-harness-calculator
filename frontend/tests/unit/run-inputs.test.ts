import { describe, expect, it } from 'vitest'
import { areasFor, blankFields, dropSampleWords, fromInputs, hasList, numberOf, toInputs, unreadable } from '@/lib/run'
import { leafChanges, mathSum, mathValue, pluralOf } from '@/lib/view'
import { words } from '@/lib/words'
import preview from '../fixtures/preview-example.json'

describe('the Run screen inputs', () => {
  it('sends a blank field as null, so it takes its default and the result names it', () => {
    const f = { ...blankFields('ft'), pasted: 'a,b\n1,2' }
    const inputs = toInputs(f, {})
    expect(inputs.demand).toBeNull()
    expect(inputs.product_type).toBeNull()
    expect(inputs.headcount).toEqual({})
    expect(inputs.wire_list).toEqual({ format: 'text', content: 'a,b\n1,2', filename: '' })
    expect(inputs.length_unit).toBe('ft')
  })

  it('reads typed numbers with a point or a decimal comma, and names a field that is not a number', () => {
    expect(numberOf('2,5')).toBe(2.5)
    expect(Number.isNaN(numberOf('1,200'))).toBe(true) // thousands or a decimal: never guessed
    expect(numberOf('1,200.5')).toBe(1200.5)
    expect(numberOf(' 4 ')).toBe(4)
    expect(Number.isNaN(numberOf('four'))).toBe(true)
    const f = { ...blankFields('m'), demand: 'four', headcount: { 'Panel area': 'x' } }
    expect(unreadable(f)).toEqual(['demand', 'headcount:Panel area'])
  })

  it('needs only the wire list, pasted or from a file', () => {
    expect(hasList(blankFields('ft'))).toBe(false)
    expect(hasList({ ...blankFields('ft'), file: { name: 'a.csv', format: 'text', content: 'x' } })).toBe(true)
  })

  it('brings last time\'s inputs back into the fields', () => {
    const f = fromInputs({ name: 'A', demand: 4, headcount: { 'Panel area': 2 }, length_unit: 'm', wire_list: { format: 'text', content: 'x', filename: '' } }, 'ft')
    expect(f).toMatchObject({ name: 'A', demand: '4', headcount: { 'Panel area': '2' }, listUnit: 'm', pasted: 'x', file: null })
  })

  it('sends the crew and the units in the job, and brings them back on the next visit', () => {
    const f = { ...blankFields('ft'), pasted: 'a,b\n1,2', crew: 'experienced', jobUnits: '4' }
    const inputs = toInputs(f, {})
    expect(inputs.crew).toBe('experienced')
    expect(inputs.job_units).toBe(4)
    expect(toInputs(blankFields('ft'), {})).toMatchObject({ crew: null, job_units: null })
    expect(fromInputs(inputs, 'ft')).toMatchObject({ crew: 'experienced', jobUnits: '4' })
    expect(unreadable({ ...f, jobUnits: 'four' })).toEqual(['jobUnits'])
  })

  it('sends the panel or product and its description trimmed, and brings them back', () => {
    const inputs = toInputs({ ...blankFields('ft'), product: ' Cabinet CC-7 ', description: 'Pump skid ' }, {})
    expect(inputs).toMatchObject({ product: 'Cabinet CC-7', description: 'Pump skid' })
    expect(fromInputs(inputs, 'ft')).toMatchObject({ product: 'Cabinet CC-7', description: 'Pump skid' })
    // Two cells pasted from a spreadsheet arrive with a tab, which the server refuses: it is sent as a space.
    const pasted = toInputs({ ...blankFields('ft'), product: 'Cabinet\tCC-7\n', description: 'Pump\r\nskid' }, {})
    expect(pasted).toMatchObject({ product: 'Cabinet CC-7', description: 'Pump skid' })
  })

  it('asks for the people of the areas the product type\'s method builds in', () => {
    const settings = {
      method_by_product: { name: '', source: '', value: { standard: 'formboard', back: null } },
      area_map: { name: '', source: '', value: { formboard: { engineering: 'Engineering', assembly: 'Formboard area', mounting: 'Panel area', prep_pack: 'Panel area' } } },
    }
    expect(areasFor(settings, 'standard')).toEqual(['Engineering', 'Formboard area', 'Panel area'])
    expect(areasFor(settings, 'back')).toEqual([])
  })
})

// The sample's name, product and description stay only while the list is the sample's: a list of the person's own
// takes them off, in whichever language the sample was loaded, so the run is not saved or exported as the sample.
describe('a wire list that replaces the sample\'s', () => {
  const ownList = { ...blankFields('ft'), pasted: 'a,b\n1,2', demand: '3', headcount: { 'Panel area': '2' }, crew: 'experienced' }

  it('blanks the sample\'s English words', () => {
    const f = dropSampleWords({ ...ownList, name: 'Sample control cabinet', product: 'Control cabinet, model CC-500', description: 'Made-up product for the published sample cabinet' })
    expect(f.name).toBe('')
    expect(f.product).toBe('')
    expect(f.description).toBe('')
  })

  it('blanks the sample\'s Spanish words', () => {
    const f = dropSampleWords({ ...ownList, name: 'Gabinete de control de muestra', product: 'Gabinete de control, modelo CC-500', description: 'Producto inventado para el gabinete de muestra publicado' })
    expect(f.name).toBe('')
    expect(f.product).toBe('')
    expect(f.description).toBe('')
  })

  it('keeps words the person typed, beside the sample\'s', () => {
    const f = dropSampleWords({ ...ownList, name: 'Pump skid order', product: 'Control cabinet, model CC-500', description: 'Line 4 retrofit' })
    expect(f.name).toBe('Pump skid order')
    expect(f.product).toBe('')
    expect(f.description).toBe('Line 4 retrofit')
  })

  it('leaves every other field as it was', () => {
    const f = dropSampleWords({ ...ownList, name: 'Sample control cabinet' })
    expect({ ...f, name: 'x' }).toEqual({ ...ownList, name: 'x' })
  })
})

describe('the figures the page leads with', () => {
  const view = preview as never
  it('come from the math, at full precision', () => {
    expect(mathValue(view, 'limit_units')).toBeCloseTo(29.80756586157016, 12)
    expect(mathSum(view, 'ties_size_')).toBe(69)
    expect(mathValue(view, 'no_such_code')).toBeNull()
  })

  it('pick a plural by the number: only 1 reads as one', () => {
    expect([pluralOf(1), pluralOf(0.2), pluralOf(2), pluralOf(29.81)]).toEqual([1, 2, 2, 2])
  })
})

describe('a setting that differs from its default', () => {
  it('lists each changed entry by its path, not the whole table twice', () => {
    const before = { formboard: { steps: [{ id: 'buzz_test', minutes: 1.35 }, { id: 'lacing', minutes: 0.25 }] } }
    const after = { formboard: { steps: [{ id: 'buzz_test', minutes: 2 }, { id: 'lacing', minutes: 0.25 }] } }
    expect(leafChanges('Method tables', before, after)).toEqual([
      { name: 'Method tables › formboard › steps › buzz_test › minutes', before: 1.35, after: 2 },
    ])
  })

  it('reads a code-style key as plain words', () => {
    expect(words('customer_file')).toBe('Customer file')
    expect(words('Panel area')).toBe('Panel area')
  })
})

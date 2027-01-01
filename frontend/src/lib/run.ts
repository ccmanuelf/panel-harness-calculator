import type { RunInputs, Setting } from '@/api'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

type Settings = Record<string, Setting>

// The Run screen's fields as typed (text, so a half-typed number is never lost) and the inputs the API takes. A blank
// field is sent as null and takes its default on the server; the result lists every default it used.
export interface RunFields {
  name: string
  product: string
  description: string
  productType: string
  demand: string
  planYear: string
  headcount: Record<string, string>
  elevations: string
  jumpers: string
  labeling: string
  cutting: string
  crew: string
  jobUnits: string
  listUnit: 'ft' | 'm'
  pasted: string
  file: { name: string, format: 'text' | 'xlsx', content: string } | null
}

export function blankFields(listUnit: 'ft' | 'm'): RunFields {
  return { name: '', product: '', description: '', productType: '', demand: '', planYear: '', headcount: {}, elevations: '', jumpers: '', labeling: '', cutting: '', crew: '', jobUnits: '', listUnit, pasted: '', file: null }
}

/**
 * A typed number, read with a point or a comma as the decimal mark; NaN when it is not a number. "1,200" could be
 * thousands or a decimal comma, so it is never guessed: it reads as not a number until it is typed with a point.
 */
export function numberOf(text: string): number {
  const cleaned = text.trim().replace(/\s/g, '')
  if (!cleaned || /^-?\d{1,3},\d{3}$/.test(cleaned))
    return Number.NaN
  const normal = /^-?\d+,\d+$/.test(cleaned) ? cleaned.replace(',', '.') : cleaned.replace(/,(?=\d{3}(\D|$))/g, '')
  return /^-?(\d+\.?\d*|\.\d+)$/.test(normal) ? Number(normal) : Number.NaN
}

/** The fields that hold text that is not a number. */
export function unreadable(f: RunFields): string[] {
  const out: string[] = []
  const check = (key: string, text: string) => {
    if (text.trim() && Number.isNaN(numberOf(text)))
      out.push(key)
  }
  check('demand', f.demand)
  check('planYear', f.planYear)
  check('elevations', f.elevations)
  check('jumpers', f.jumpers)
  check('jobUnits', f.jobUnits)
  for (const [area, text] of Object.entries(f.headcount))
    check(`headcount:${area}`, text)
  return out
}

export const hasList = (f: RunFields) => !!(f.file?.content || f.pasted.trim())

// The words the sample fills in, in either language (filled in the language of the page it was loaded on).
const sampleWords = {
  name: [en.sample.name, es.sample.name],
  product: [en.sample.product, es.sample.product],
  description: [en.sample.description, es.sample.description],
}

/**
 * The fields once the wire list is replaced, typed, pasted or from a file: a name, product or description that still
 * holds the sample's own words goes blank, since the list is no longer the sample's and a run saved or exported under
 * its name would say it is. Words the person typed stay, and so does every other field.
 */
export function dropSampleWords(f: RunFields): RunFields {
  const keys = (['name', 'product', 'description'] as const).filter(key => sampleWords[key].includes(f[key]))
  if (!keys.length)
    return f
  const out = { ...f }
  for (const key of keys)
    out[key] = ''
  return out
}

const num = (text: string) => (text.trim() ? numberOf(text) : null)
const oneLine = (text: string) => text.replace(/[\u0000-\u001F\u007F]+/g, ' ').trim()

/**
 * The planner's request body. The untouched sample says so (`sample: true`, the key left out otherwise, so every other
 * order's body is as it was): it carries its own method for that run, which the server checks it is still the sample
 * before it applies.
 */
export function toInputs(f: RunFields, overrides: Record<string, unknown>, sample = false): RunInputs {
  return {
    name: f.name.trim(),
    // One line each: a tab or line break pasted from a spreadsheet becomes a space, which the server accepts.
    product: oneLine(f.product),
    description: oneLine(f.description),
    product_type: f.productType || null,
    demand: num(f.demand),
    plan_year: num(f.planYear),
    headcount: Object.fromEntries(Object.entries(f.headcount).filter(([, v]) => v.trim()).map(([k, v]) => [k, numberOf(v)])),
    estimated_elevations: num(f.elevations),
    estimated_jumpers: num(f.jumpers),
    labeling: f.labeling || null,
    cutting: f.cutting || null,
    crew: (f.crew || null) as RunInputs['crew'],
    job_units: num(f.jobUnits),
    length_unit: f.listUnit,
    wire_list: f.file
      ? { format: f.file.format, content: f.file.content, filename: f.file.name }
      : { format: 'text', content: f.pasted, filename: '' },
    overrides,
    ...(sample ? { sample: true as const } : {}),
  }
}

/** Last time's inputs, back into the fields. */
export function fromInputs(last: Partial<RunInputs>, listUnit: 'ft' | 'm'): RunFields {
  const text = (v: unknown) => (v === null || v === undefined ? '' : String(v))
  const list = last.wire_list
  return {
    name: text(last.name),
    product: text(last.product),
    description: text(last.description),
    productType: text(last.product_type),
    demand: text(last.demand),
    planYear: text(last.plan_year),
    headcount: Object.fromEntries(Object.entries(last.headcount ?? {}).map(([k, v]) => [k, text(v)])),
    elevations: text(last.estimated_elevations),
    jumpers: text(last.estimated_jumpers),
    labeling: text(last.labeling),
    cutting: text(last.cutting),
    crew: text(last.crew),
    jobUnits: text(last.job_units),
    listUnit: last.length_unit === 'm' ? 'm' : last.length_unit === 'ft' ? 'ft' : listUnit,
    pasted: list && !list.filename ? list.content : '',
    file: list?.filename ? { name: list.filename, format: list.format, content: list.content } : null,
  }
}

/**
 * The sample cabinet's own method (the owner, Dec 23, 2026: "Sample carries method", "Point-to-point"): while the sample
 * is untouched its run takes this method, even where a site set another, as the server does (backend/app/sample.py,
 * which a test holds equal). Any change makes the order the person's own, and the product type's method applies.
 */
export const SAMPLE_METHOD = 'point_to_point'

/**
 * The sample cabinet's own crew (the owner, Jan 1, 2027: "Sample experienced"): while the sample is untouched its run
 * takes this crew as its default, as the server does (backend/app/sample.py, which a test holds equal). An order of the
 * person's own takes the crew its run names, or the run default, learning as shipped.
 */
export const SAMPLE_CREW = 'experienced'

/** The method a run takes: the sample's own while it is untouched, else the one set for the product type, if any. */
export function methodFor(settings: Settings, productType: string, sample = false): string | null {
  return sample ? SAMPLE_METHOD : (settings.method_by_product?.value?.[productType] ?? null)
}

/** The areas a product type's method builds in, in their order: the people fields. */
export function areasFor(settings: Settings, productType: string, sample = false): string[] {
  const method = methodFor(settings, productType, sample)
  const map = method ? settings.area_map?.value?.[method] : null
  return map ? [...new Set(Object.values(map) as string[])] : []
}

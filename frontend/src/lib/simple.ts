import type { RunInputs, SavedView, Setting } from '@/api'
import type { Formula, FormulaWords } from '@/lib/formula'
import type { RunFields } from '@/lib/run'
import { formula, quantity, subtract } from '@/lib/formula'
import { areasFor, blankFields, methodFor, numberOf, toInputs } from '@/lib/run'
import { rounded } from '@/lib/units'
import { mathValue } from '@/lib/view'

type Settings = Record<string, Setting>

// The simple first screen ("Can my crew build N units this week?") asks for three things: the job's wire list, the
// week's demand and the people in each shop area. Everything else is left blank, exactly as a person would leave it
// on the full planner, so the server fills it from the site's current settings and "Defaults for a run". This module
// turns those few inputs into the planner's own fields and then into the planner's own request body (lib/run.ts
// toInputs), so the simple screen and the planner send the same body for the same order and the answer is the
// planner's answer. It works out no figure of its own.

export interface SimpleOrder {
  /** The wire list as pasted; ignored while a file is chosen, as on the planner. */
  pasted: string
  file: RunFields['file']
  /** The unit the list's route lengths are read in. */
  listUnit: 'ft' | 'm'
  /** Units this week, as typed; blank takes the run default. */
  demand: string
  /** People in each shop area, as typed; blank takes the run default. */
  people: string
  /** The sample order (its wire list and its week), untouched. */
  sample: boolean
}

/** The words the planner fills in with the sample: its run name, the product and its description. */
export interface SampleWords { name: string, product: string, description: string }

export function blankOrder(listUnit: 'ft' | 'm'): SimpleOrder {
  return { pasted: '', file: null, listUnit, demand: '', people: '', sample: false }
}

/**
 * The sample's week on this screen (the owner, Dec 23: "Yes" to a sample that comes with a week's demand and crew
 * filled in, so it reads like a real week): one unit, three people in each shop area. They are typed values, as a
 * person would type them, so the planner's own sample (demand and people blank) stays as it is. The sample carries its
 * own method (lib/run.ts SAMPLE_METHOD), so its three people go to that method's shop area.
 */
export const SAMPLE_WEEK = { demand: '1', people: '3' } as const

export function sampleOrder(list: string): SimpleOrder {
  // The sample list's route lengths are in feet, whatever the units switch says (as on the planner).
  return { pasted: list, file: null, listUnit: 'ft', demand: SAMPLE_WEEK.demand, people: SAMPLE_WEEK.people, sample: true }
}

export const hasOrderList = (o: SimpleOrder) => !!(o.file?.content || o.pasted.trim())

/** The product type a run takes when the planner's field is left blank. */
export const productInEffect = (settings: Settings) => String(settings.run_defaults?.value?.product_type ?? '')

/** The area the run's method gives its engineering lines, if it has a method (the sample's own while untouched). */
export function engineeringArea(settings: Settings, productType: string, sample = false): string | null {
  const method = methodFor(settings, productType, sample)
  const map = method ? settings.area_map?.value?.[method] : null
  return map?.engineering ?? null
}

/**
 * The shop areas: the areas the planner asks people for (its people fields, lib/run.ts areasFor), less the area the
 * engineering lines go to. Engineering keeps its setting; the people typed here go to each of these. The untouched
 * sample takes its own method's areas, as the planner does for it.
 */
export function shopAreas(settings: Settings, productType: string, sample = false): string[] {
  const engineering = engineeringArea(settings, productType, sample)
  return areasFor(settings, productType, sample).filter(area => area !== engineering)
}

/** The inputs that are not numbers, by name, so the page can say which and send nothing. */
export function unreadableInputs(o: SimpleOrder): ('demand' | 'people')[] {
  const out: ('demand' | 'people')[] = []
  if (o.demand.trim() && Number.isNaN(numberOf(o.demand)))
    out.push('demand')
  if (o.people.trim() && Number.isNaN(numberOf(o.people)))
    out.push('people')
  return out
}

/**
 * The planner's fields for this order, as a person would type it on the planner: the wire list and its unit, the
 * demand, and the same number of people in each shop area. Every other field stays blank. The sample carries the
 * words the planner fills in with it.
 */
export function plannerFields(o: SimpleOrder, settings: Settings, sampleWords: SampleWords): RunFields {
  const fields = blankFields(o.listUnit)
  fields.pasted = o.pasted
  fields.file = o.file ? { ...o.file } : null
  fields.demand = o.demand
  if (o.people.trim()) {
    for (const area of shopAreas(settings, productInEffect(settings), o.sample))
      fields.headcount[area] = o.people
  }
  if (o.sample) {
    fields.name = sampleWords.name
    fields.product = sampleWords.product
    fields.description = sampleWords.description
  }
  return fields
}

/**
 * The request body the simple screen sends: the planner's own body for the same order, with no one-run changes. The
 * untouched sample says so, as the planner's does, and carries its own method.
 */
export function simpleBody(o: SimpleOrder, settings: Settings, sampleWords: SampleWords): RunInputs {
  return toInputs(plannerFields(o, settings, sampleWords), {}, o.sample)
}

/**
 * The answer's figures, all read from the server's answer: the units a week at the limiting area (the planner's
 * headline, from the math) and the demand the run used. Whether the week holds the demand is the planner's own
 * test (demand above capacity colours its card as a warning).
 */
export function weekAnswer(view: SavedView | null) {
  const capacity = mathValue(view, 'limit_units')
  const demand = view?.result.demand ?? null
  if (capacity == null || demand == null)
    return null
  return { capacity, demand, enough: demand <= capacity }
}

/**
 * The step under the answer that shows what is to spare or short: a plain difference of the two figures above, each
 * as it is shown (two decimals, rounded half up as everywhere on the page), so it can be redone by hand.
 */
export function gapFormula(
  answer: { capacity: number, demand: number, enough: boolean },
  names: { limit: string, demand: string, spare: string, short: string },
  unit: string,
  words?: FormulaWords,
): Formula {
  const capacity = quantity(names.limit, rounded(answer.capacity, 2), 2)
  const demand = quantity(names.demand, rounded(answer.demand, 2), 2)
  return answer.enough
    ? formula(names.spare, subtract(capacity, demand), 2, unit, words)
    : formula(names.short, subtract(demand, capacity), 2, unit, words)
}

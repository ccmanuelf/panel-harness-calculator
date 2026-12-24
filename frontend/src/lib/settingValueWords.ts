// The words inside a setting's value on the Spanish page: the field names of its tables (product type, stage,
// driver) and the shipped keys and names it holds (product types, areas, methods, steps, stages, counts, sizes, and
// the catalog's shipped part and item names). The English page keeps them as plain words (lib/words.ts). A name that
// is not word for word a shipped one, and the catalog's codes, gauges and wire ranges, stay as typed. A test holds
// every key and shipped name in the seed file to a Spanish word here, save those spelled the same in both languages
// (tests/unit/setting-value-words.test.ts).
import { i18n } from '@/i18n'
import { AREAS_ES, driverName, PRODUCTS_ES, stageName, STEPS_ES } from './names'
import { words } from './words'

// The field names of the settings' tables and of the run defaults.
const FIELDS_ES: Record<string, string> = {
  product_type: 'Tipo de producto',
  demand: 'Demanda',
  headcount: 'Personas por área',
  labeling: 'Método de etiquetado',
  cutting: 'Método de corte',
  crew: 'Cuadrilla',
  job_units: 'Unidades en este trabajo',
  id: 'Clave',
  name: 'Nombre',
  stage: 'Etapa',
  driver: 'Se cuenta por',
  minutes: 'Minutos',
  kind: 'Tipo',
  percent: 'Porcentaje',
  base: 'Base',
  part: 'Parte',
  code: 'Código',
  gauge: 'Calibre',
  unit: 'Unidad',
  cost_per_unit: 'Costo por unidad',
  size: 'Tamaño',
  style: 'Estilo',
  wire_range: 'Rango de cable',
  item: 'Artículo',
  quantity_per_unit: 'Cantidad por unidad',
  applies_to: 'Aplica a',
  enabled_by: 'Activado por',
  source: 'Origen',
  steps: 'Pasos',
}

// Shipped keys by their English names, so the Spanish follows the names the page already uses.
const PRODUCT_KEYS: Record<string, string> = {
  standard: 'Standard panel',
  back: 'Back panel',
  swing_door: 'Swing door',
  side: 'Side panel',
  other: 'Other',
}
const STEP_IDS: Record<string, string> = {
  add_jumpers: 'Add jumpers',
  bubble_wrap: 'Bubble wrap',
  bundle_ids: 'Bundle and sub-bundle IDs',
  buzz_test: 'Buzz test',
  cable_consumption: 'Cable consumption',
  connect_torque: 'Connect and torque',
  count_point_to_point: 'Count point-to-point wires',
  crate: 'Crate',
  eng_elevations: 'Elevations (engineering)',
  eng_grounds: 'Grounds (engineering)',
  eng_jumpers: 'Jumpers (engineering)',
  eng_terminations: 'Terminations (engineering)',
  eng_tie_wraps: 'Tie wraps (engineering)',
  film: 'Film',
  final_inspection: 'Final inspection',
  fit_crimp: 'Fit and crimp',
  fit_elevations: 'Fit against elevations',
  formboard_tooling: 'Formboard tooling',
  hold_to_board: 'Hold bundles to board',
  import_export_declaration: 'Import/export declaration',
  job_engineering: 'Job engineering',
  kit_cut: 'Kitting and cut to length',
  lacing: 'Lacing',
  main_bundle: 'Main bundle forming',
  mount_to_rack: 'Mount to rack',
  mounting_devices: 'Mounting devices',
  plot_board_setup: '1:1 plot and board setup',
  rack_prep: 'Rack prep',
  skid_anchoring: 'Skid anchoring',
  strapping: 'Strapping',
  sub_bundle_forming: 'Sub-bundle forming',
  terminal_strip_ids: 'Terminal strip IDs',
  tie_to_anchors: 'Tie to anchors',
  tie_to_clamps: 'Tie to clamps',
  tie_wrapping: 'Tie wrapping',
  trim_excess: 'Trim excess',
  trim_fit_crimp: 'Trim excess, fit and crimp',
  unit_weighed: 'Unit weighed',
  visual_inspection: 'Visual inspection',
  visual_inspection_mounting: 'Visual inspection, mounting',
  wire_cutting: 'Wire cutting',
  wire_labeling: 'Wire labeling',
  wire_marking: 'Wire marking',
  wiring: 'Wiring',
}
// The catalog's shipped part and item names, the same as backend/app/mathview.py MATERIALS_ES (a test holds the two
// equal), so the Settings screen, the answer and the reports name them alike.
const MATERIALS_ES: Record<string, string> = {
  'Wire, 10 AWG': 'Cable, 10 AWG',
  'Wire, 12 AWG': 'Cable, 12 AWG',
  'Wire, 14 AWG': 'Cable, 14 AWG',
  'Wire, 16 AWG': 'Cable, 16 AWG',
  'Wire, 18 AWG': 'Cable, 18 AWG',
  'Wire, 20 AWG': 'Cable, 20 AWG',
  'Ring terminal, 16-14 AWG, #8 stud': 'Terminal de anillo, 16-14 AWG, perno #8',
  'Ring terminal, 12-10 AWG, #10 stud': 'Terminal de anillo, 12-10 AWG, perno #10',
  'Ferrule, 18 AWG': 'Puntera, 18 AWG',
  'Ferrule, 14 AWG': 'Puntera, 14 AWG',
  'Fork terminal, 16-14 AWG, #6 stud': 'Terminal de horquilla, 16-14 AWG, perno #6',
  'Tie wrap, medium': 'Cincho, mediano',
  'Tie wrap, small': 'Cincho, chico',
  'Tie wrap, long': 'Cincho, largo',
  'Tape': 'Cinta',
  'ID tag': 'Etiqueta de identificación',
  'Carton': 'Caja de cartón',
  'Pallet': 'Tarima',
}
const SIZES_ES: Record<string, string> = { small: 'Chico', medium: 'Mediano', long: 'Largo' }
const UNITS_ES: Record<string, string> = { ft: 'ft', pc: 'pz', roll: 'Rollo' }
const STYLES_ES: Record<string, string> = { barrel: 'Barril', stud: 'Perno' }
const KINDS_ES: Record<string, string> = { percent: 'Porcentaje' }
// The catalog's own fields: a code, gauge or wire range stays as written, and a part or item reads in Spanish only
// when it is a shipped catalog name, even when it matches a step or product name.
const CATALOG = new Set(['part', 'item', 'code', 'gauge', 'wire_range'])
const NAMED = new Set(['part', 'item'])
const capital = (text: string | null) => (text === null ? null : text.charAt(0).toUpperCase() + text.slice(1))
// A table line whose minutes come from another setting names that setting.
const SETTING_REFS: Record<string, string> = {
  labeling: 'labeling_methods',
  cutting: 'cutting_methods',
  engineering_per_cable_foot: 'engineering_per_cable_foot',
}
const STAGES = ['engineering', 'assembly', 'mounting', 'prep_pack']
const DRIVERS = ['wires', 'terminations', 'devices', 'bundles', 'sub_bundles', 'jumpers', 'elevations', 'grounds',
  'cable_ft', 'ties', 'job', 'unit']

// A word from the Spanish locale file, whatever language the page shows at the moment of the call.
function t(path: string): string | null {
  let at: unknown = i18n.global.getLocaleMessage('es')
  for (const part of path.split('.'))
    at = at && typeof at === 'object' ? (at as Record<string, unknown>)[part] : undefined
  return typeof at === 'string' ? at : null
}
const METHOD_NAMES: Record<string, string> = { 'Point-to-point wiring': 'point_to_point', 'Formboard harness': 'formboard' }

// A shipped key or name in Spanish, or null when it is not one the app ships.
function shipped(text: string): string | null {
  if (PRODUCT_KEYS[text])
    return PRODUCTS_ES[PRODUCT_KEYS[text]!]!
  if (STEP_IDS[text])
    return STEPS_ES[STEP_IDS[text]!] ?? null
  return PRODUCTS_ES[text] ?? AREAS_ES[text] ?? STEPS_ES[text] ?? t(`run.methods.${METHOD_NAMES[text] ?? text}`)
    ?? (STAGES.includes(text) ? stageName(text, 'es') : null) ?? SIZES_ES[text] ?? null
}

/** A field name or a key inside a setting's value. */
export function keyWord(key: string, lang: string): string {
  if (lang !== 'es')
    return words(key)
  return FIELDS_ES[key] ?? shipped(key) ?? words(key)
}

/** A text inside a setting's value, under the field `under` when it sits in a table row. */
export function valueWord(text: string, lang: string, under?: string): string {
  if (under && CATALOG.has(under))
    return lang === 'es' && NAMED.has(under) ? MATERIALS_ES[text] ?? text : text
  if (lang !== 'es')
    return words(text)
  return shipped(text) ?? (DRIVERS.includes(text) ? driverName(text, 'es') : null) ?? UNITS_ES[text] ?? STYLES_ES[text]
    ?? KINDS_ES[text] ?? (SETTING_REFS[text] ? t(`words.setting.${SETTING_REFS[text]}.name`) : null)
    ?? capital(t(`result.curve.${text}`)) ?? capital(t(`source.${text}`)) ?? words(text)
}

// Plain names for what the engine names in English: areas, steps, stages and the counts from the wire list.
// The same words as backend/app/mathview.py, so the page and the reports say the same thing. A name a configurator
// changed is shown as they wrote it.
import { words } from './words'

export const AREAS_ES: Record<string, string> = {
  'Engineering': 'Ingeniería',
  'Formboard area': 'Área de formboard',
  'Panel area': 'Área de panel'
}

export const STEPS_ES: Record<string, string> = {
  'Job engineering': 'Ingeniería del trabajo',
  'Wire labeling': 'Etiquetado de cables',
  'Wire cutting': 'Corte de cables',
  'Mounting devices': 'Montaje de dispositivos',
  'Wiring': 'Cableado',
  'Trim excess, fit and crimp': 'Recorte, ajuste y engarce',
  'Point-to-point (buzz) test': 'Prueba de continuidad',
  'Connect and torque': 'Conexión y torque',
  'Final inspection': 'Inspección final',
  'Unit weighed': 'Pesado de la unidad',
  'Rack prep': 'Preparación del rack',
  'Mount to rack': 'Montaje en rack',
  'Bubble wrap': 'Plástico de burbuja',
  'Film': 'Película',
  'Crate': 'Huacal',
  'Skid anchoring': 'Anclaje a la tarima',
  'Strapping': 'Flejado',
  'Import/export declaration': 'Declaración de importación y exportación',
  'Terminal strip IDs': 'Identificación de tiras de terminales',
  'Bundle and sub-bundle IDs': 'Identificación de mazos y submazos',
  'Count point-to-point wires': 'Conteo de cables punto a punto',
  'Jumpers (engineering)': 'Puentes (ingeniería)',
  'Elevations (engineering)': 'Elevaciones (ingeniería)',
  'Grounds (engineering)': 'Tierras (ingeniería)',
  'Cable consumption': 'Consumo de cable',
  'Terminations (engineering)': 'Terminaciones (ingeniería)',
  'Tie wraps (engineering)': 'Cinchos (ingeniería)',
  'Formboard tooling': 'Herramental del formboard',
  '1:1 plot and board setup': 'Plano 1:1 y preparación del tablero',
  'Kitting and cut to length': 'Kit y corte a medida',
  'Wire marking': 'Marcado de cables',
  'Main bundle forming': 'Formado del mazo principal',
  'Sub-bundle forming': 'Formado de submazos',
  'Tie wrapping': 'Encinchado',
  'Hold bundles to board': 'Sujetar los mazos al tablero',
  'Add jumpers': 'Agregar puentes',
  'Lacing': 'Amarre',
  'Trim excess': 'Recorte de excedentes',
  'Fit and crimp': 'Ajuste y engarce',
  'Buzz test': 'Prueba de continuidad',
  'Visual inspection': 'Inspección visual',
  'Fit against elevations': 'Ajuste a las elevaciones',
  'Tie to clamps': 'Sujetar a las abrazaderas',
  'Tie to anchors': 'Sujetar a las anclas',
  'Visual inspection, mounting': 'Inspección visual, montaje'
}

const STAGES: Record<string, [string, string]> = {
  'engineering': [
    'Engineering',
    'Ingeniería'
  ],
  'assembly': [
    'Assembly',
    'Ensamble'
  ],
  'mounting': [
    'Mounting',
    'Montaje'
  ],
  'prep_pack': [
    'Prep and pack',
    'Preparación y empaque'
  ]
}

const DRIVERS: Record<string, [string, string]> = {
  'wires': [
    'Wires',
    'Cables'
  ],
  'terminations': [
    'Terminations (wire ends)',
    'Terminaciones (puntas de cable)'
  ],
  'devices': [
    'Devices',
    'Dispositivos'
  ],
  'bundles': [
    'Bundles',
    'Mazos'
  ],
  'sub_bundles': [
    'Sub-bundles',
    'Submazos'
  ],
  'jumpers': [
    'Jumpers',
    'Puentes'
  ],
  'elevations': [
    'Elevations',
    'Elevaciones'
  ],
  'grounds': [
    'Grounds',
    'Tierras'
  ],
  'cable_ft': [
    'Route length, all wire (ft)',
    'Largo de ruta, todo el cable (ft)'
  ],
  'ties': [
    'Tie wraps applied',
    'Cinchos aplicados'
  ],
  'job': [
    'Jobs per unit',
    'Trabajos por unidad'
  ],
  'unit': [
    'Units',
    'Unidades'
  ]
}

export const areaName = (area: string, lang: string) => (lang === 'es' ? AREAS_ES[area] ?? area : area)
export const stepName = (step: string, lang: string) => (lang === 'es' ? STEPS_ES[step] ?? step : step)
export const stageName = (stage: string, lang: string) => STAGES[stage]?.[lang === 'es' ? 1 : 0] ?? words(stage)
export const driverName = (driver: string, lang: string) => DRIVERS[driver]?.[lang === 'es' ? 1 : 0] ?? words(driver)

export const PRODUCTS_ES: Record<string, string> = {
  'Standard panel': 'Tablero estándar',
  'Back panel': 'Panel trasero',
  'Swing door': 'Puerta abatible',
  'Side panel': 'Panel lateral',
  'Other': 'Otro'
}
export const productName = (name: string, lang: string) => (lang === 'es' ? PRODUCTS_ES[name] ?? name : name)
/** The product types by key, each name in the page's language (a shipped name in Spanish; a name a configurator wrote
 * stays as written). The same words as backend/app/exports.py. */
export const productNames = (types: Record<string, string> | undefined, lang: string): Record<string, string> =>
  Object.fromEntries(Object.entries(types ?? {}).map(([key, name]) => [key, productName(name, lang)]))

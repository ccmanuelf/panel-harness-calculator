// The settings' names, units and notes in the page's language. The words live in the locale files under "words";
// the backend's words.py holds the same Spanish for its messages, and its test keeps the two equal. The English
// locale holds the seed file's own words: a setting shows the Spanish only while the backend still sends that shipped
// English, so a note a PowerUser or Admin rewrote shows as they wrote it.
import en from '@/locales/en.json'
import es from '@/locales/es.json'
import { i18n } from '@/i18n'
import { PRODUCTS_ES } from './names'

type Field = 'name' | 'unit' | 'note'
interface Written { name: string, unit?: string, note?: string }

type Words = { words: { setting: Record<string, Partial<Record<Field, string>>> } }
const shipped = (en as Words).words.setting
const shippedEs = (es as Words).words.setting
const shippedVersionNote = (en as { words: { versionNote: { shipped: string } } }).words.versionNote.shipped

function word(key: string, field: Field, written: string | undefined): string {
  const path = `words.setting.${key}.${field}`
  if (!written || shipped[key]?.[field] !== written || !i18n.global.te(path))
    return written ?? ''
  return i18n.global.t(path)
}

export const settingName = (key: string, s: Written) => word(key, 'name', s.name)
export const settingUnit = (key: string, s: Written) => word(key, 'unit', s.unit)
export const settingNote = (key: string, s: Written) => word(key, 'note', s.note)

/** Every way a page shows this setting's note: a shipped note in English and in Spanish, any other as written. An
 * edit box opened in one language and saved in the other still holds the shipped note, not a note of its own. */
export function settingNoteShown(key: string, s: Written): string[] {
  const written = s.note ?? ''
  if (!written || shipped[key]?.note !== written)
    return [written]
  return [written, shippedEs[key]?.note ?? written]
}

// The note the Run screen's method pick saves, in either language as earlier versions wrote it ("Method for Standard
// panel: Formboard harness, picked on the Run screen"); since Dec 23 it is saved in English and read in the page's.
const METHODS = ['formboard', 'point_to_point'] as const
const pattern = (template: string) => new RegExp(`^${template.replace(/[.*+?^$()|[\]\\]/g, '\\$&')
  .replace('{product}', '(.+)').replace('{method}', '(.+)')}$`)
// The simple first screen saves its own wording, so the note says where the pick was made.
const NOTE_KEYS = ['run.methodNote', 'simple.methodNote'] as const
const methodNotes = [
  { key: NOTE_KEYS[0], read: pattern(en.run.methodNote) },
  { key: NOTE_KEYS[0], read: pattern(es.run.methodNote) },
  { key: NOTE_KEYS[1], read: pattern(en.simple.methodNote) },
  { key: NOTE_KEYS[1], read: pattern(es.simple.methodNote) },
]

function methodPickNote(note: string): string | null {
  for (const { key: noteKey, read } of methodNotes) {
    const found = read.exec(note)
    if (!found)
      continue
    const [, product, method] = found
    const key = METHODS.find(k => method === en.run.methods[k] || method === es.run.methods[k])
    if (!key)
      return null
    const english = Object.entries(PRODUCTS_ES).find(([, spanish]) => spanish === product)?.[0] ?? product!
    const lang = i18n.global.locale.value
    return i18n.global.t(noteKey, { product: lang === 'es' ? PRODUCTS_ES[english] ?? english : english, method: i18n.global.t(`run.methods.${key}`) })
  }
  return null
}

/** The note the method pick saves: always in English, the words its readers translate (methodPickNote). The planner's
 * pick says the Run screen; the simple first screen's says its own. */
export const methodPickSaved = (product: string, method: 'formboard' | 'point_to_point', where: typeof NOTE_KEYS[number] = 'run.methodNote') =>
  i18n.global.t(where, { product, method: en.run.methods[method] }, { locale: 'en' })

/** A settings version's note: the seed version's note and the method pick's in the page's language, any other as its
 * author wrote it. */
export const versionNote = (note: string) => (note === shippedVersionNote
  ? i18n.global.t('words.versionNote.shipped')
  : methodPickNote(note) ?? note)

/** Who saved a settings version or a result: the solo user and the seed file in the page's words, an account as its
 * name. The saved list says the solo user's runs were run on this computer (soloKey). */
export function personName(name: string, soloKey = 'words.people.solo'): string {
  if (name === en.words.people.solo)
    return i18n.global.t(soloKey)
  if (name === en.words.people.seed)
    return i18n.global.t('words.people.seed')
  return name
}

/** A result's name: a blank one, "Untitled run" as earlier versions stored it and the sample's name (filled in the
 * language of the page it was saved on) in the page's words; any other as typed. */
export function runName(name: string): string {
  if (name === '' || name === en.run.nameHint || name === es.run.nameHint)
    return i18n.global.t('run.nameHint')
  if (name === en.sample.name || name === es.sample.name)
    return i18n.global.t('sample.name')
  return name
}

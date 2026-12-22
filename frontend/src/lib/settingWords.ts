// The settings' names, units and notes in the page's language. The words live in the locale files under "words";
// the backend's words.py holds the same Spanish for its messages, and its test keeps the two equal. The English
// locale holds the seed file's own words: a setting shows the Spanish only while the backend still sends that shipped
// English, so a note a PowerUser or Admin rewrote shows as they wrote it.
import en from '@/locales/en.json'
import { i18n } from '@/i18n'

type Field = 'name' | 'unit' | 'note'
interface Written { name: string, unit?: string, note?: string }

const shipped = (en as { words: { setting: Record<string, Partial<Record<Field, string>>> } }).words.setting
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

/** A settings version's note: the seed version's note in the page's language, any other as its author wrote it. */
export const versionNote = (note: string) => (note === shippedVersionNote ? i18n.global.t('words.versionNote.shipped') : note)

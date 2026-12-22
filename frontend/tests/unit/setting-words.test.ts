import { afterEach, describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'
import { settingName, settingNote, settingUnit, versionNote } from '@/lib/settingWords'

// The settings read in the page's language. The backend's test_words.py keeps these words equal to the seed file's
// English and to the Spanish the backend writes in its messages.
describe('setting words', () => {
  afterEach(() => {
    i18n.global.locale.value = 'en'
  })

  const pace = {
    name: 'Experienced crew pace',
    unit: '% of the table minutes',
    note: 'An experienced crew works the steps with a learning cushion in this share of the table minutes. The table minutes are set for people not yet fully proficient and run about 3 times a published study\'s, so a third is the starting estimate. Replace it with your own measured pace.',
  }

  it('shows the backend words in English and the Spanish ones in Spanish', () => {
    expect(settingName('experienced_crew_percent', pace)).toBe('Experienced crew pace')
    expect(settingUnit('experienced_crew_percent', pace)).toBe('% of the table minutes')
    i18n.global.locale.value = 'es'
    expect(settingName('experienced_crew_percent', pace)).toBe('Ritmo de la cuadrilla con experiencia')
    expect(settingUnit('experienced_crew_percent', pace)).toBe('% de los minutos de la tabla')
    expect(settingNote('experienced_crew_percent', pace)).toMatch(/^Una cuadrilla con experiencia/)
    expect(settingName('experienced_crew_steps', { name: 'Steps with a learning cushion' })).toBe('Pasos con margen de aprendizaje')
    expect(settingUnit('rates', { name: 'Labor rate per area', unit: '$/h' })).toBe('$/h')
  })

  it('keeps a note someone rewrote, an unknown setting and a missing note as the backend sent them', () => {
    i18n.global.locale.value = 'es'
    expect(settingNote('experienced_crew_percent', { ...pace, note: 'Measured in March.' })).toBe('Measured in March.')
    expect(settingName('a_new_one', { name: 'A new one' })).toBe('A new one')
    expect(settingNote('ramp_weeks', { name: 'Ramp weeks' })).toBe('')
  })

  it('reads the seed version note in Spanish and any other as written', () => {
    expect(versionNote('Shipped defaults')).toBe('Shipped defaults')
    i18n.global.locale.value = 'es'
    expect(versionNote('Shipped defaults')).toBe('Valores de fábrica')
    expect(versionNote('New crimp minutes')).toBe('New crimp minutes')
  })
})

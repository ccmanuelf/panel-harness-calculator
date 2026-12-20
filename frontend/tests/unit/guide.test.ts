import type { Role } from '@/api'
import { createApp, h } from 'vue'
import { describe, expect, it } from 'vitest'
import { i18n, language } from '@/i18n'
import GuideScreen from '@/screens/GuideScreen.vue'
import { splitGuide } from '@/lib/guide'
import en from '@/guide/en.md?raw'
import es from '@/guide/es.md?raw'

function render(role: Role | null) {
  const host = document.createElement('div')
  document.body.append(host)
  createApp({ render: () => h(GuideScreen, { role }) }).use(i18n).mount(host)
  return host.textContent ?? ''
}

describe('the User Guide', () => {
  it('splits off the PowerUser part in both languages', () => {
    expect(splitGuide(en).powerUser.startsWith('## For PowerUser and Admin')).toBe(true)
    expect(splitGuide(es).powerUser.startsWith('## Para Usuario avanzado y Administrador')).toBe(true)
    expect(splitGuide(en).everyone).not.toContain('Labor cost per area')
  })

  it('shows the PowerUser part, with its worked examples, only to PowerUser and Admin', () => {
    language.value = 'en'
    expect(render('Creator')).not.toContain('For PowerUser and Admin')
    expect(render('Reader')).not.toContain('Expect cost per unit')
    expect(render('PowerUser')).toContain('Expect cost per unit: 67.98')
    expect(render('Admin')).toContain('For PowerUser and Admin')
    language.value = 'es'
    expect(render('Creator')).not.toContain('Para Usuario avanzado')
    expect(render('Admin')).toContain('Esperado costo por unidad: 67.98')
    language.value = 'en'
  })
})

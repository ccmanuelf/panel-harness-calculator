import { createApp, h, nextTick, ref } from 'vue'
import { describe, expect, it } from 'vitest'
import NativeSelect from '@/components/shared/NativeSelect.vue'

// The box a phone shows over the select names the option the select holds, word for word, and follows it when the
// person picks another; the select keeps its id and label, and a class given goes on the whole control.
describe('the shared select', () => {
  it('shows the chosen option\'s whole words in its box and follows a new pick', async () => {
    const options = [
      { value: 'Reader', label: 'Lector: ve los resultados guardados' },
      { value: 'PowerUser', label: 'Usuario avanzado: además cambia ajustes, tarifas y costos' },
    ]
    const role = ref('PowerUser')
    const host = document.createElement('div')
    document.body.append(host)
    createApp({
      render: () => h(NativeSelect, {
        'id': 'role', 'aria-label': 'Role', 'class': 'w-44', options, 'modelValue': role.value,
        'onUpdate:modelValue': (v: string) => { role.value = v },
      }),
    }).mount(host)
    const select = host.querySelector('select')!
    const shown = host.querySelector('[data-select-text]')!
    expect(select.id).toBe('role')
    expect(select.getAttribute('aria-label')).toBe('Role')
    expect(host.firstElementChild!.classList.contains('w-44')).toBe(true)
    expect(host.firstElementChild!.id).toBe('')
    expect(select.value).toBe('PowerUser')
    expect(shown.textContent).toBe('Usuario avanzado: además cambia ajustes, tarifas y costos')

    select.value = 'Reader'
    select.dispatchEvent(new Event('change'))
    await nextTick()
    expect(role.value).toBe('Reader')
    expect(shown.textContent).toBe('Lector: ve los resultados guardados')
    host.remove()
  })
})

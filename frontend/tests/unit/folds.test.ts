import { afterEach, describe, expect, it } from 'vitest'
import { createApp, defineComponent, h, nextTick } from 'vue'
import FoldButton from '@/components/calc/FoldButton.vue'
import { i18n } from '@/i18n'
import { reveal, useFolds } from '@/lib/folds'

// The working detail under the answer starts folded (reviewer feedback, Dec 21). This mounts a section built the way
// ResultDetails builds each one: a heading row with the fold button, and the content behind it. The browser tests
// check the real result screen.

const Section = defineComponent({
  props: { id: { type: String, required: true }, name: { type: String, default: undefined } },
  setup(props) {
    const fold = useFolds(() => [props.id])
    return () => h('section', { id: props.id }, [
      h('div', { class: 'ph' }, [h(FoldButton, {
        'controls': `${props.id}-body`,
        'name': props.name,
        'open': fold[props.id],
        'onUpdate:open': (v: boolean) => { fold[props.id] = v },
      })]),
      h('div', { 'id': `${props.id}-body`, 'style': fold[props.id] ? {} : { display: 'none' }, 'data-testid': 'body' }, 'Units per week = (A) ÷ (B)'),
    ])
  },
})

afterEach(() => {
  document.body.innerHTML = ''
  i18n.global.locale.value = 'en'
})

function render(id: string, name?: string) {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(Section, { id, name }) }).use(i18n)
  app.mount(host)
  const button = host.querySelector('button') as HTMLButtonElement
  const body = host.querySelector('[data-testid="body"]') as HTMLElement
  return { app, button, body }
}

describe('a folded section of working detail', () => {
  it('starts folded behind a button that says what it opens and names its section for a screen reader', () => {
    const { button, body } = render('lines', 'Work lines')
    expect(button.getAttribute('aria-expanded')).toBe('false')
    expect(button.getAttribute('aria-controls')).toBe(body.id)
    expect(button.textContent?.trim()).toBe('Show')
    expect(button.getAttribute('aria-label')).toBe('Show Work lines')
    expect(body.style.display).toBe('none')
    // Folded is not removed: the content is on the page, one press away
    expect(body.textContent).toContain('Units per week')
  })

  it('opens and closes with its button, and says so', async () => {
    const { button, body } = render('lines', 'Work lines')
    button.click()
    await nextTick()
    expect(button.getAttribute('aria-expanded')).toBe('true')
    expect(button.getAttribute('aria-label')).toBe('Hide Work lines')
    expect(body.style.display).toBe('')
    button.click()
    await nextTick()
    expect(body.style.display).toBe('none')
  })

  it('opens from a link that points at it, such as See the math, and is forgotten when it leaves the page', async () => {
    const { app, button } = render('run-math')
    expect(reveal('run-math')).toBe(true)
    await nextTick()
    expect(button.getAttribute('aria-expanded')).toBe('true')
    expect(reveal('not-on-the-page')).toBe(false)
    app.unmount()
    expect(reveal('run-math')).toBe(false)
  })

  it('speaks Spanish', async () => {
    i18n.global.locale.value = 'es'
    const { button } = render('lines', 'Líneas de trabajo')
    await nextTick()
    expect(button.textContent?.trim()).toBe('Mostrar')
    expect(button.getAttribute('aria-label')).toBe('Mostrar Líneas de trabajo')
  })
})

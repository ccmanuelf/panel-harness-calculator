<script setup lang="ts">
import type { Lang, RunInputs, SavedView, SettingsAnswer } from '@/api'
import type { Formula } from '@/lib/formula'
import type { SimpleOrder } from '@/lib/simple'
import { IconAlertTriangle, IconCircleCheck, IconChevronDown, IconFileUpload, IconGauge, IconHistory, IconInfoCircle, IconMathFunction, IconStack2 } from '@tabler/icons-vue'
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerCard from '@/components/calc/AnswerCard.vue'
import FormulaLine from '@/components/calc/FormulaLine.vue'
import MathStep from '@/components/calc/MathStep.vue'
import SampleNote from '@/components/calc/SampleNote.vue'
import WireGrid from '@/components/harness/WireGrid.vue'
import { api, ApiError, readAsBase64 } from '@/api'
import { units } from '@/composables/useUnits'
import { language } from '@/i18n'
import { areaName, productNames } from '@/lib/names'
import { blankOrder, engineeringArea, gapFormula, hasOrderList, productInEffect, SAMPLE_WEEK, sampleOrder, shopAreas, simpleBody, unreadableInputs, weekAnswer } from '@/lib/simple'
import { lengthUnit, plain, shown } from '@/lib/units'
import { pluralOf } from '@/lib/view'
import { numberOf } from '@/lib/run'
import { words } from '@/lib/words'
import { isDemo } from '@/session'
import sampleList from '@/sample/sample-control-cabinet.csv?raw'

// The simple first screen (the owner, Dec 23): one floor question, three inputs a supervisor already knows (the job's
// wire list, the week's demand, the people in each shop area) and one answer. Everything else is the site's current
// settings and the planner's defaults: the screen sends the planner's own request body for the same order
// (lib/simple.ts) to the planner's own live-answer route, and every number here is read from that answer, but for
// the units a week to spare or short, which is the plain difference of two of its figures as shown (lib/simple.ts
// gapFormula). The full planner is one tap away, filled with this order.
const props = defineProps<{ settings: SettingsAnswer, canRun: boolean, configurator: boolean }>()
const emit = defineEmits<{ openPlanner: [inputs: RunInputs, sample: boolean, people: string], openSaved: [] }>()

const { t, te } = useI18n()
const s = computed(() => props.settings.settings)
const runDefaults = computed(() => (s.value.run_defaults?.value ?? {}) as Record<string, any>)
const productTypes = computed(() => productNames(s.value.product_types?.value as Record<string, string> | undefined, language.value))
const methodWord = (key: string) => (te(`run.methods.${key}`) ? t(`run.methods.${key}`) : words(key))
const n = (v: number | null | undefined, d: number) => shown(v, d, language.value)

// ----------------------------------------------------------------- the order
const order = ref<SimpleOrder>(sampleOrder(sampleList))
// The sample note names the sample's week too, since its demand and crew are made up like its wire list.
const sampleSource = computed(() => `${t('sample.source')} ${t('simple.sampleWeek', { demand: SAMPLE_WEEK.demand, people: SAMPLE_WEEK.people }, pluralOf(Number(SAMPLE_WEEK.demand)))}`)
const sampleWords = () => ({ name: t('sample.name'), product: t('sample.product'), description: t('sample.description') })

const product = computed(() => productInEffect(s.value))
// The untouched sample carries its own method (lib/run.ts SAMPLE_METHOD), so its areas are that method's.
const shop = computed(() => shopAreas(s.value, product.value, order.value.sample))
const engineering = computed(() => engineeringArea(s.value, product.value, order.value.sample))

function edited() {
  order.value.sample = false
}
function startOwn() {
  order.value = blankOrder(lengthUnit(units.value))
  nextTick(() => grid.value?.focus())
}
// The grid sends the list it now holds as text (a cell changed, a block pasted, a whole list pasted), as the planner's
// does: a file chosen before gives way to it.
const grid = ref<InstanceType<typeof WireGrid> | null>(null)
const gridList = computed(() => (order.value.file
  ? { format: order.value.file.format, content: order.value.file.content }
  : order.value.pasted ? { format: 'text' as const, content: order.value.pasted } : null))
function gridEdited(text: string) {
  order.value.file = null
  order.value.pasted = text
  edited()
}
function sampleBack() {
  order.value = sampleOrder(sampleList)
  nextTick(() => document.getElementById('simple-demand')?.focus())
}
// A new list follows the units switch; a list already typed keeps the unit it was typed in (as on the planner).
watch(units, () => {
  if (!hasOrderList(order.value))
    order.value.listUnit = lengthUnit(units.value)
})

async function onFile(event: Event) {
  const input = event.target as HTMLInputElement
  const chosen = input.files?.[0]
  if (!chosen)
    return
  const xlsx = /\.xlsx$/i.test(chosen.name)
  order.value.file = { name: chosen.name, format: xlsx ? 'xlsx' : 'text', content: xlsx ? await readAsBase64(chosen) : await chosen.text() }
  input.value = ''
  edited()
}
function dropFile() {
  order.value.file = null
  edited()
}

// The question reads the demand as typed; until a number is typed it asks about this week's units, and so it does for
// a Reader, who sees no inputs.
const question = computed(() => {
  const typed = props.canRun && order.value.demand.trim() ? numberOf(order.value.demand) : Number.NaN
  return Number.isFinite(typed) && typed > 0
    ? t('simple.ask', { n: plain(typed, language.value, 2) }, pluralOf(typed))
    : t('simple.askBlank')
})
const join = (items: string[]) => (items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} ${t('simple.and')} ${items.at(-1)}`)
const peopleHelp = computed(() => (shop.value.length
  ? t('simple.peopleHelp', { areas: join(shop.value.map(a => areaName(a, language.value))), engineering: areaName(engineering.value ?? 'Engineering', language.value) })
  : t('simple.peopleHelpNone')))

// ----------------------------------------------------------------- the live answer (the planner's route)
const view = ref<SavedView | null>(null)
const problems = ref<string[]>([])
const stopped = ref(false)

function readProblems(): string[] {
  const label = { demand: t('simple.demandHead'), people: t('simple.peopleHead') }
  return unreadableInputs(order.value).map(key => t('run.notANumber', { field: label[key] }))
}

const body = () => simpleBody(order.value, s.value, sampleWords())

let timer: ReturnType<typeof setTimeout> | undefined
let asked = 0
watch([order, language, units, s], () => {
  clearTimeout(timer)
  const found = readProblems()
  if (!props.canRun || !hasOrderList(order.value) || found.length) {
    asked++
    view.value = null
    stopped.value = false
    problems.value = found
    return
  }
  timer = setTimeout(refresh, 300)
}, { deep: true, immediate: true })
onBeforeUnmount(() => clearTimeout(timer))

async function refresh() {
  const mine = ++asked
  try {
    const answer = await api.preview(body(), language.value as Lang, units.value)
    if (mine !== asked)
      return
    view.value = answer
    problems.value = []
    stopped.value = false
  }
  catch (error) {
    if (mine !== asked)
      return
    view.value = null
    problems.value = error instanceof ApiError ? error.problems : [String(error)]
    // Known by the server's code, not its words, which come in the page's language (as on the planner).
    stopped.value = error instanceof ApiError && error.problem === 'method-not-set'
  }
}

// The method stop (spec S1): an order of the person's own stops as the planner stops and shows the server's words; the
// untouched sample carries its own method and never stops here. The quick screen holds
// no pick of product type, method, labeling, cutting, plan year or crew (the owner, Dec 23; its one select is the wire
// list's length unit), so the method is picked on the full planner, which this order opens filled in; everyone else
// is told who sets it, as on the planner.

// ----------------------------------------------------------------- what the answer says, all read from the server
const r = computed(() => view.value?.result ?? null)
const week = computed(() => weekAnswer(view.value))
const value = computed(() => (week.value ? n(week.value.capacity, 2) : null))
const unit = computed(() => t('answer.unit', pluralOf(week.value?.capacity)))
const limit = computed(() => r.value?.areas.find(a => a.area === r.value?.limit_area) ?? null)
const second = computed(() => {
  if (!r.value || !limit.value)
    return ''
  const needed = limit.value.headcount_needed
  return t('answer.second', {
    area: areaName(limit.value.area, language.value),
    people: t('answer.people', { n: n(needed, 1) }, pluralOf(needed)),
    demand: t('answer.demand', { n: plain(r.value.demand, language.value, 2) }, pluralOf(r.value.demand)),
  })
})
const emptyText = computed(() => problems.value[0] ?? (view.value && !week.value ? t('simple.noLimit') : t('answer.empty')))
const gap = computed<Formula | null>(() => (week.value
  ? gapFormula(week.value, { limit: t('simple.fLimit'), demand: t('simple.fDemand'), spare: t('simple.fSpare'), short: t('simple.fShort') }, t('simple.fUnit'))
  : null))
const verdict = computed(() => {
  if (!week.value || !gap.value)
    return ''
  const g = gap.value.result.value
  if (week.value.enough)
    return g === 0 ? t('simple.exact') : t('simple.yes', { gap: n(g, 2) }, pluralOf(g))
  return g === 0 ? t('simple.noTiny') : t('simple.no', { gap: n(g, 2) }, pluralOf(g))
})
// The area the method gives its engineering lines, by name only: an efficiency of 1 is no sign of it (a 100 % target
// gives every area 1).
const isEngineering = (area: string) => area === engineering.value
const help = computed(() => {
  if (!week.value || week.value.enough || !limit.value)
    return ''
  const area = areaName(limit.value.area, language.value)
  return isEngineering(limit.value.area) ? t('simple.helpEngineering', { area }) : t('simple.helpShop', { area })
})
const verdictLine = computed(() => (help.value ? `${verdict.value} ${help.value}` : verdict.value))
const shopPeople = computed(() => r.value?.areas.find(a => !isEngineering(a.area))?.headcount ?? null)
const condition = computed(() => {
  if (!r.value)
    return ''
  return t('simple.condition', {
    people: t('simple.person', { n: plain(shopPeople.value, language.value, 2) }, pluralOf(shopPeople.value)),
    engineering: areaName(engineering.value ?? 'Engineering', language.value),
    target: plain(r.value.ramp_settings.target_percent, language.value, 2),
  })
})
const areaTiles = computed(() => (r.value?.areas ?? []).map(a => ({
  area: a.area,
  name: areaName(a.area, language.value),
  limit: a.area === r.value?.limit_area,
  engineering: isEngineering(a.area),
  units: n(a.units_per_week, 2),
  unit: t('answer.unit', pluralOf(a.units_per_week)),
  detail: t('simple.areaDetail', {
    h: n(a.hours_per_unit, 4),
    hpw: plain(a.hours_per_week, language.value, 2),
    needed: t('answer.people', { n: n(a.headcount_needed, 1) }, pluralOf(a.headcount_needed)),
  }),
})))

// ----------------------------------------------------------------- see how it's figured
const open = ref(false)
// The sample's own method, as the server recorded it for this run (a one-run change with the scope "sample").
const sampleMethod = computed(() => (view.value?.differs_from_default ?? []).some(d => d.scope === 'sample' && d.key === 'method_by_product'))
// The sample's own crew, recorded the same way on the run defaults' crew.
const sampleCrew = computed(() => (view.value?.differs_from_default ?? []).some(d => d.scope === 'sample' && d.key === 'run_defaults'))
const uses = computed(() => {
  const res = r.value
  if (!res)
    return []
  const hours = [...new Set(res.areas.map(a => a.hours_per_week))]
  const eng = res.areas.find(a => isEngineering(a.area))
  return [
    { key: 'product', label: t('simple.uProduct'), value: `${productTypes.value[res.product_type] ?? words(res.product_type)} · ${methodWord(res.method)}${sampleMethod.value ? ` ${t('simple.sampleMethod')}` : ''}` },
    { key: 'year', label: t('run.planYear'), value: String(res.plan_year) },
    ...(hours.length === 1
      ? [{ key: 'hours', label: t('simple.uHours'), value: `${plain(hours[0], language.value, 2)} h` }]
      : res.areas.map(a => ({ key: `hours:${a.area}`, label: t('simple.uHoursArea', { area: areaName(a.area, language.value) }), value: `${plain(a.hours_per_week, language.value, 2)} h` }))),
    ...(eng ? [{ key: 'engineering', label: t('run.people', { area: areaName(eng.area, language.value) }), value: plain(eng.headcount, language.value, 2) }] : []),
    { key: 'target', label: t('simple.uTarget'), value: `${plain(res.ramp_settings.target_percent, language.value, 2)} %` },
    ...(res.crew ? [{ key: 'crew', label: t('run.crew'), value: `${methodWord(res.crew)}${sampleCrew.value ? ` ${t('simple.sampleMethod')}` : ''}` }] : []),
    { key: 'methods', label: `${t('run.labeling')} · ${t('run.cutting')}`, value: `${methodWord(res.labeling)} · ${methodWord(res.cutting)}` },
    ...(res.job_units != null ? [{ key: 'job', label: t('run.jobUnits'), value: plain(res.job_units, language.value, 0) }] : []),
  ]
})
// The capacity steps of the planner's own math: minutes per unit by area, each area's capacity and the limit.
const steps = computed(() => (view.value?.math ?? []).filter(step => step.ref === 'minutes' || step.ref === 'limit' || step.ref.startsWith('area:')))
const asFormula = (f: unknown) => f as Formula

// The planner opens on this same order: the untouched sample stays the sample there, with its week typed in and its own
// method, so both screens show the same answer; any other order is the person's own. The people go along as typed too:
// where no product type has a method yet an order of the person's own has no shop area to carry them, and the planner
// puts them in each shop area once its pick gives the method's areas.
function openPlanner() {
  emit('openPlanner', body(), order.value.sample, order.value.people)
}
</script>

<template>
  <div class="@container" data-testid="simple-screen">
    <div class="shell-wrap simple">
      <h2 id="simple-ask" class="ask" data-testid="simple-question">{{ question }}</h2>

      <section v-if="!canRun" class="panel reader" aria-labelledby="simple-ask" data-testid="simple-reader">
        <p class="rnote"><IconInfoCircle class="ic" aria-hidden="true" />{{ t('simple.reader') }}</p>
        <button type="button" class="obtn" data-testid="simple-open-saved" @click="emit('openSaved')">
          <IconHistory class="ic" aria-hidden="true" />{{ t('simple.readerOpen') }}
        </button>
      </section>

      <div v-else class="grid">
        <section class="panel" aria-labelledby="simple-ask" data-testid="simple-inputs">
          <div class="block">
            <p class="step"><span class="n" aria-hidden="true">1</span><span id="simple-list-label">{{ t('simple.listHead') }}</span></p>
            <p id="simple-list-help" class="help">{{ t('simple.listHelp') }}</p>
            <p v-if="order.file" class="filel" data-testid="simple-file-chosen">
              <IconFileUpload class="ic" aria-hidden="true" />{{ t('run.fileChosen', { name: order.file.name }) }}
              <button type="button" class="obtn" @click="dropFile">{{ t('run.clearFile') }}</button>
            </p>
            <WireGrid
              ref="grid"
              :list="gridList"
              labelled-by="simple-list-label"
              described-by="simple-list-help"
              data-testid="simple-wire-list"
              @edit="gridEdited"
            />
            <div class="listbar">
              <label class="obtn file">
                <IconFileUpload class="ic" aria-hidden="true" />{{ t('run.file') }}
                <input type="file" accept=".csv,.txt,.tsv,.xlsx" class="sr-only" data-testid="simple-wire-file" @change="onFile">
              </label>
              <span class="inline">
                <label for="simple-list-unit">{{ t('run.listUnit') }}</label>
                <select id="simple-list-unit" v-model="order.listUnit" @change="edited">
                  <option value="ft">{{ t('run.feet') }}</option>
                  <option value="m">{{ t('run.meters') }}</option>
                </select>
              </span>
            </div>
          </div>

          <div class="block">
            <p class="step"><span class="n" aria-hidden="true">2</span><label for="simple-demand">{{ t('simple.demandHead') }}</label></p>
            <p id="simple-demand-help" class="help">{{ t('simple.demandHelp') }}</p>
            <input id="simple-demand" v-model="order.demand" class="t num" inputmode="decimal" autocomplete="off" :placeholder="t('run.defaultIs', { value: runDefaults.demand ?? 1 })" aria-describedby="simple-demand-help" data-testid="simple-demand" @input="edited">
          </div>

          <div class="block">
            <p class="step"><span class="n" aria-hidden="true">3</span><label for="simple-people">{{ t('simple.peopleHead') }}</label></p>
            <p id="simple-people-help" class="help">{{ peopleHelp }}</p>
            <input id="simple-people" v-model="order.people" class="t num" inputmode="decimal" autocomplete="off" :placeholder="t('run.defaultIs', { value: runDefaults.headcount ?? 1 })" aria-describedby="simple-people-help" data-testid="simple-people" @input="edited">
          </div>

          <div v-if="problems.length" role="alert" class="problem" data-testid="simple-problems">
            <p>{{ t('run.problems') }}</p>
            <ul>
              <li v-for="problem in problems" :key="problem">{{ problem }}</li>
            </ul>
            <div v-if="stopped" class="stopnote" data-testid="simple-method-stop">
              <template v-if="configurator">
                <p>{{ isDemo ? t('simple.pickOnPlannerDemo') : t('simple.pickOnPlanner') }}</p>
                <button type="button" class="obtn planner" data-testid="simple-stop-planner" @click="openPlanner">
                  <IconStack2 class="ic" aria-hidden="true" /><span>{{ t('simple.plannerShort') }}</span>
                </button>
              </template>
              <p v-else>{{ t('run.askForMethod') }}</p>
            </div>
          </div>
        </section>

        <div class="answer-col">
          <AnswerCard
            label-id="simple-answer-label"
            :label="t('simple.label')"
            :value="value"
            :unit="unit"
            :second="second"
            :empty="emptyText"
            :tone="week && !week.enough ? 'warning' : 'normal'"
          >
            <template #icon>
              <IconGauge class="ic" aria-hidden="true" />
            </template>
            <p v-if="verdict" class="verdict" :class="{ short: !week!.enough }" data-testid="simple-verdict">
              <IconCircleCheck v-if="week!.enough" class="ic" aria-hidden="true" />
              <IconAlertTriangle v-else class="ic" aria-hidden="true" />
              <span>{{ verdictLine }}</span>
            </p>
            <p v-if="condition" class="cond" data-testid="simple-condition">{{ condition }}</p>
            <h3 class="sub">{{ t('simple.areasHead') }}</h3>
            <ul class="tiles" data-testid="simple-areas">
              <li v-for="a in areaTiles" :key="a.area" class="tile" :class="{ limit: a.limit }" :data-area="a.area">
                <p class="name">{{ a.name }}<span v-if="a.limit" class="flag">{{ t('side.limit') }}</span><span v-if="a.engineering" class="muted">{{ t('simple.atSetting') }}</span></p>
                <p class="buy"><b class="num">{{ a.units }}</b> {{ a.unit }}</p>
                <p class="detail num">{{ a.detail }}</p>
              </li>
            </ul>
          </AnswerCard>

          <div class="after">
            <SampleNote :sample="order.sample" :source="sampleSource" />
            <button v-if="order.sample" type="button" class="link" data-testid="simple-start-own" @click="startOwn">{{ t('simple.startOwn') }}</button>
            <button v-else type="button" class="link" data-testid="simple-sample-back" @click="sampleBack">{{ t('simple.sampleBack') }}</button>
          </div>

          <template v-if="view && week">
            <button
              type="button"
              class="obtn howbtn"
              :aria-expanded="open ? 'true' : 'false'"
              aria-controls="simple-how"
              data-testid="simple-how-toggle"
              @click="open = !open"
            >
              <span class="hl"><IconMathFunction class="ic" aria-hidden="true" />{{ open ? t('simple.hide') : t('simple.how') }}</span>
              <IconChevronDown class="ic chev" :class="{ up: open }" aria-hidden="true" />
            </button>
            <div v-show="open" id="simple-how" class="how" data-testid="simple-how">
              <h3 class="sub">{{ t('simple.uses') }}</h3>
              <dl class="uses" data-testid="simple-uses">
                <template v-for="u in uses" :key="u.key">
                  <dt>{{ u.label }}</dt>
                  <dd class="num" :data-use="u.key">{{ u.value }}</dd>
                </template>
              </dl>
              <p class="note">{{ t('simple.usesNote') }}</p>
              <h3 class="sub">{{ t('simple.stepsHead') }}</h3>
              <p class="note">{{ t('calc.mathRead') }}</p>
              <MathStep v-for="(step, i) in steps" :key="`${step.ref}-${i}`" :index="i + 1" :title="step.title" :result="step.result">
                <FormulaLine v-for="f in step.formulas" :key="f.code" :formula="asFormula(f)" />
              </MathStep>
              <MathStep v-if="gap" :index="steps.length + 1" :title="t('simple.gapStep')" :result="`${n(gap.result.value, 2)} ${t('simple.fUnit')}`">
                <FormulaLine :formula="gap" />
              </MathStep>
              <button type="button" class="obtn planner" data-testid="simple-open-planner" @click="openPlanner">
                <IconStack2 class="ic" aria-hidden="true" /><span>{{ t('simple.planner') }}</span>
              </button>
            </div>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.simple { padding-top: 22px; padding-bottom: 28px; }
.ask { font: 800 clamp(28px, 4.2cqi, 42px)/1.08 var(--font-display); letter-spacing: -0.01em; margin: 0 0 16px; max-width: 24ch; overflow-wrap: anywhere; }
.grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; align-items: start; }
@container (min-width: 880px) {
  .grid { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
  .answer-col { position: sticky; top: 16px; }
}
.panel { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); box-shadow: var(--shadow-card); padding: 18px 18px 20px; min-width: 0; }
.block + .block { margin-top: 20px; padding-top: 16px; border-top: 1px solid var(--border); }
.step { display: flex; align-items: center; gap: 8px; font: 700 18px/1.3 var(--font-display); margin: 0 0 4px; }
.step label { cursor: pointer; }
.step .n { display: inline-grid; place-items: center; flex: none; width: 26px; height: 26px; border-radius: 50%; background: var(--secondary); border: 1px solid var(--border-strong); font: 700 14px/1 var(--font-sans); }
.help { margin: 0 0 10px; font-size: 15px; color: var(--subtle-foreground); }
.t, select { width: 100%; min-width: 0; border: 1px solid var(--input); border-radius: var(--radius-md); background: var(--card); color: var(--foreground); }
.t { min-height: 46px; padding: 0 12px; font-size: 17px; }
.t.num { text-align: right; }
.t::placeholder { color: var(--subtle-foreground); }
.t:focus, select:focus { outline: 2px solid var(--ring); outline-offset: 2px; border-color: var(--ring); }
.listbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; margin-top: 8px; }
.file { position: relative; }
.inline { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 14px; color: var(--muted-foreground); }
.inline select { width: auto; min-height: 44px; padding: 0 10px; font-size: 16px; }
.filel { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 15px; margin: 0; overflow-wrap: anywhere; }
.problem { margin: 14px 0 0; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--warning-line); background: var(--warning-soft); color: var(--foreground); font-size: 15px; }
.problem p { margin: 0 0 4px; font-weight: 600; }
.problem ul { margin: 0; padding-left: 20px; }
.stopnote { margin-top: 10px; }
.verdict { display: flex; gap: 10px; align-items: flex-start; border-radius: 12px; padding: 10px 12px; margin: 4px 0 10px; font-size: 17px; line-height: 1.35; font-weight: 600; background: var(--success-soft); color: var(--success); text-wrap: pretty; }
.verdict .ic { margin-top: 2px; }
.verdict.short { background: var(--card); color: var(--warning); border: 1px solid var(--warning-line); }
.cond { font-size: 15px; color: var(--muted-foreground); margin: 0 0 8px; }
.sub { font-size: 16px; font-weight: 700; margin: 14px 0 6px; }
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(12rem, 1fr)); gap: 8px; margin: 0; padding: 0; list-style: none; }
.tile { border: 1px solid var(--border); border-radius: 12px; padding: 10px 12px; background: var(--card); min-width: 0; }
.tile.limit { border-color: var(--primary); box-shadow: inset 4px 0 0 var(--primary); }
.tile p { margin: 0; }
.name { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-weight: 700; font-size: 15px; }
.flag { font-size: 14px; font-weight: 600; color: var(--primary); border: 1px solid var(--primary); border-radius: 999px; padding: 0 8px; }
.muted { font-size: 14px; font-weight: 500; color: var(--muted-foreground); }
.buy { font-size: 15px; color: var(--muted-foreground); }
.buy b { font: 800 26px/1.1 var(--font-display); color: var(--foreground); letter-spacing: -0.01em; }
.detail { font-size: 14px; color: var(--muted-foreground); overflow-wrap: anywhere; }
.after { display: flex; flex-wrap: wrap; align-items: center; gap: 0 12px; margin-top: 10px; }
.after :deep(.snote) { flex: 1 1 100%; margin: 0; }
.link { border: 0; background: none; padding: 0 2px; min-height: 44px; min-width: 44px; color: var(--primary); font-weight: 600; cursor: pointer; text-decoration: underline; text-underline-offset: 3px; font-size: 15px; }
.howbtn { margin-top: 12px; width: 100%; justify-content: space-between; border-color: var(--primary); color: var(--primary); font-size: 15px; }
.hl { display: inline-flex; align-items: center; gap: 6px; }
.chev { transition: transform var(--duration-fast); }
.chev.up { transform: rotate(180deg); }
.how { margin-top: 12px; background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 14px 16px 16px; min-width: 0; }
.how .sub:first-child { margin-top: 0; }
.uses { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 12px; font-size: 15px; margin: 0; }
.uses dt { color: var(--muted-foreground); }
.uses dd { margin: 0; text-align: right; font-weight: 600; overflow-wrap: anywhere; }
.note { font-size: 14px; color: var(--subtle-foreground); margin: 8px 0; }
.planner { margin-top: 14px; width: 100%; white-space: normal; text-align: left; line-height: 1.3; padding-block: 8px; }
.reader { display: flex; flex-direction: column; align-items: flex-start; gap: 12px; max-width: 60ch; }
.rnote { display: flex; gap: 10px; align-items: flex-start; margin: 0; font-size: 16px; color: var(--foreground); }
.rnote .ic { margin-top: 3px; color: var(--subtle-foreground); }
@container (max-width: 700px) {
  .simple { padding-top: 14px; }
  .panel { padding: 14px; }
}
@container (max-width: 480px) {
  .uses { grid-template-columns: minmax(0, 1fr); gap: 0; }
  .uses dd { text-align: left; margin-bottom: 6px; }
}
</style>

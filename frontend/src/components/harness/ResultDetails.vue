<script setup lang="ts">
import type { Line, SavedView } from '@/api'
import type { Formula } from '@/lib/formula'
import { IconAlertTriangle, IconListDetails, IconMathFunction, IconSettings, IconTable } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import FoldButton from '@/components/calc/FoldButton.vue'
import FormulaLine from '@/components/calc/FormulaLine.vue'
import MathStep from '@/components/calc/MathStep.vue'
import { units } from '@/composables/useUnits'
import { language } from '@/i18n'
import { useFolds } from '@/lib/folds'
import { areaName, driverName, stageName, stepName } from '@/lib/names'
import { lengthOf, plain, shown } from '@/lib/units'
import { keyWord, valueWord } from '@/lib/settingValueWords'
import { leafChanges } from '@/lib/view'
import { words } from '@/lib/words'

// Under the answer: the inputs that took a default, the math behind every number (rule 16), the warnings by row,
// the full tables, and what this run changed. Rates and costs show only when the server sent them (PowerUser and
// Admin). The math and the five full tables start folded, each behind its own button, so the answer leads; the inputs
// that took a default, every warning and what this run changed always show.
const props = defineProps<{ view: SavedView, mathId: string, productTypes?: Record<string, string> }>()
const { t, te } = useI18n()
const ids = computed(() => ({
  math: props.mathId,
  // In the report's order: capacity (areas, then the ramp-up), material, labor (the work lines), then the counts.
  areas: `${props.mathId}-areas`,
  ramp: `${props.mathId}-ramp`,
  material: `${props.mathId}-material`,
  lines: `${props.mathId}-lines`,
  counts: `${props.mathId}-counts`,
}))
const fold = useFolds(() => Object.values(ids.value))

const r = computed(() => props.view.result)
const lang = computed(() => language.value)
const n = (v: number | null | undefined, d: number) => shown(v, d, lang.value)
const hasCosts = computed(() => r.value.total_cost !== undefined)
const asFormula = (f: unknown) => f as Formula
// "estimated count" → source.estimated_count, "derived (legacy)" → source.derived_legacy.
const sourceKey = (tag: string) => `source.${tag.replace(/[ ()]+/g, '_').replace(/^_|_$/g, '')}`
const source = (tag: string) => (te(sourceKey(tag)) ? t(sourceKey(tag)) : words(tag))
const method = (key: string) => (te(`run.methods.${key}`) ? t(`run.methods.${key}`) : words(key))
const product = (key: string) => props.productTypes?.[key] ?? words(key)
// A changed entry's path: the setting's name, then each key under it; on the Spanish page a shipped area, method,
// product type, step id or field name (crew, job units, percent) reads in Spanish, as the reports print it and as the
// Settings screen names it. English keeps the keys as plain words.
function path(name: string) {
  const [first, ...rest] = name.split(' › ')
  const part = (p: string) => {
    if (lang.value !== 'es')
      return words(p)
    const area = areaName(p, lang.value)
    return area !== p ? area : te(`run.methods.${p}`) ? t(`run.methods.${p}`) : props.productTypes?.[p] ?? keyWord(p, lang.value)
  }
  return [words(first!), ...rest.map(part)].join(' › ')
}
// A value in the page's language when it is a shipped key or name (a method, an area, a product type). `field` is the
// last key of a changed entry's path, as the Settings screen passes it, so a shipped part or item name reads in
// Spanish there too, and a code, gauge, wire range or a name that is not word for word a shipped one stays as typed.
const value = (v: unknown, field?: string) => (typeof v === 'number' ? plain(v, lang.value, 6) : v === null || v === undefined ? t('settings.notSet') : typeof v === 'string' ? valueWord(v, lang.value, field) : JSON.stringify(v))
const field = (name: string) => name.split(' › ').pop()

// Every input that took a default, with the value it took, so a default is never mistaken for a typed value.
const defaults = computed(() => r.value.defaults_used.map((d) => {
  if (d.key.startsWith('headcount:'))
    return { key: d.key, label: t('defaults.people', { area: areaName(d.key.slice(10), lang.value) }), value: t('defaults.assigned', { n: plain(Number(d.value), lang.value, 2) }, d.value === 1 ? 1 : 2) }
  if (d.key === 'demand')
    return { key: d.key, label: t('run.demand'), value: t('answer.demand', { n: plain(Number(d.value), lang.value, 2) }, d.value === 1 ? 1 : 2) }
  if (d.key === 'plan_year')
    return { key: d.key, label: t('run.planYear'), value: String(d.value) }
  if (d.key === 'job_units')
    return { key: d.key, label: t('run.jobUnits'), value: plain(Number(d.value), lang.value, 0) }
  if (d.key === 'product_type')
    return { key: d.key, label: t('run.productType'), value: product(String(d.value)) }
  return { key: d.key, label: t(`run.${d.key}`), value: method(String(d.value)) }
}))

// The engine names a legacy difference by its driver's key ("driver: sub_bundles"); the page says it in words.
const legacyItem = (item: string) => item.replace(/\b[a-z]+(?:_[a-z]+)+\b/g, key => driverName(key, lang.value))
// What a line is counted by: a percent line names the stages its share is taken of, in the page's language, as the
// reports print it ("% of Assembly + Mounting"); any other line names its count.
const lineDriver = (l: Line) => (l.kind === 'percent'
  ? t('result.percentOf', { base: (l.base ?? []).map(b => stageName(b, lang.value)).join(' + ') })
  : driverName(l.driver, lang.value))
const ramp = computed(() => r.value.ramp ?? [])
const rampAreas = computed(() => Object.keys(ramp.value[0]?.areas ?? {}))
// The sample's own method (a one-run change with the scope "sample") is the one entry it set, for its product type;
// the site's other entries in that setting are not this run's.
const changes = computed(() => (props.view.differs_from_default ?? []).flatMap(d =>
  leafChanges(d.name, d.default, d.value).map((c) => {
    const sample = d.scope === 'sample' && c.name === `${d.name} › ${d.sample_key}`
    return { ...c, sample, oneRun: d.scope === 'sample' ? sample : d.one_run }
  })))
const material = computed(() => r.value.material.map((m) => {
  const wire = m.kind === 'wire' && m.unit === 'ft'
  return {
    ...m,
    unit: wire ? lengthOf(1, units.value).unit : m.unit,
    quantity: wire ? lengthOf(m.quantity, units.value).value : m.quantity,
    per_week: m.per_week == null ? null : wire ? lengthOf(m.per_week, units.value).value : m.per_week,
    // A wire price is kept per foot; per meter it is the same money for fewer, longer units.
    cost_per_unit: wire && m.cost_per_unit != null ? m.cost_per_unit / lengthOf(1, units.value).value : m.cost_per_unit,
    decimals: wire ? 2 : 0,
  }
}))
const counts = computed(() => Object.entries(r.value.drivers).map(([key, d]) => key === 'cable_ft'
  ? { key, name: t('result.routeLength'), value: n(lengthOf(d.value, units.value).value, 2), unit: lengthOf(1, units.value).unit, source: d.source, note: d.note }
  : { key, name: driverName(key, lang.value), value: plain(d.value, lang.value, 2), unit: '', source: d.source, note: d.note }))
</script>

<template>
  <div class="details" data-testid="result">
    <section v-if="defaults.length" class="panel" aria-labelledby="defaults-heading" data-testid="defaults-used">
      <div class="ph">
        <h3 id="defaults-heading" class="hic"><IconListDetails class="ic" aria-hidden="true" />{{ t('defaults.title') }}</h3>
        <span class="muted">{{ t('defaults.lead') }}</span>
      </div>
      <ul class="chips">
        <li v-for="d in defaults" :key="d.key" class="dchip" :data-default="d.key"><span>{{ d.label }}</span><b class="num">{{ d.value }}</b></li>
      </ul>
    </section>

    <section v-if="view.math?.length" :id="ids.math" class="panel math-panel" :class="{ folded: !fold[ids.math] }" :aria-labelledby="`${mathId}-heading`" data-testid="math">
      <div class="ph">
        <h3 :id="`${mathId}-heading`" class="hic" tabindex="-1"><IconMathFunction class="ic" aria-hidden="true" />{{ t('calc.mathTitle') }}</h3>
        <span class="muted">{{ t('calc.mathLead') }}</span>
        <FoldButton v-model:open="fold[ids.math]" :controls="`${ids.math}-body`" :show="t('calc.fold.showMath')" :hide="t('calc.fold.hideMath')" />
      </div>
      <div v-show="fold[ids.math]" :id="`${ids.math}-body`" data-testid="math-body">
        <p class="mread">{{ t('calc.mathRead') }}</p>
        <MathStep v-for="(step, i) in view.math" :key="`${step.ref}-${i}`" :index="i + 1" :title="step.title" :result="step.result">
          <FormulaLine v-for="f in step.formulas" :key="f.code" :formula="asFormula(f)" />
        </MathStep>
      </div>
    </section>

    <section v-if="r.warnings.length || r.ignored_rows.length" class="panel warn" aria-labelledby="warnings-heading" data-testid="warnings">
      <div class="ph">
        <h3 id="warnings-heading" class="hic"><IconAlertTriangle class="ic" aria-hidden="true" />{{ t('result.warnings') }}</h3>
      </div>
      <ul class="wl">
        <li v-for="(w, i) in r.warnings" :key="i"><b v-if="w.row != null">{{ t('result.row', { row: w.row }) }}:</b> {{ w.message }}</li>
        <li v-for="(g, i) in r.ignored_rows" :key="`i${i}`">
          <b>{{ g.to_row ? t('result.rows', { from: g.row, to: g.to_row }) : t('result.row', { row: g.row }) }}:</b> {{ t('result.ignored') }} {{ g.reason }}
        </li>
      </ul>
    </section>

    <section :id="ids.areas" class="panel" :class="{ folded: !fold[ids.areas] }" aria-labelledby="areas-table-heading" data-testid="areas-section">
      <div class="ph">
        <h3 id="areas-table-heading" class="hic"><IconTable class="ic" aria-hidden="true" />{{ t('result.capacity') }}</h3>
        <span class="muted">{{ t('result.methodLine', { method: method(r.method), product: product(r.product_type), mode: t(`result.mode.${r.mode}`) }) }}</span>
        <FoldButton v-model:open="fold[ids.areas]" :controls="`${ids.areas}-body`" :name="t('result.capacity')" />
      </div>
      <div v-show="fold[ids.areas]" :id="`${ids.areas}-body`" class="scroll">
        <table data-testid="areas">
          <thead>
            <tr>
              <th>{{ t('result.col.area') }}</th>
              <th class="r">{{ t('result.col.minutes') }}</th>
              <th class="r">{{ t('result.col.hoursPerUnit') }}</th>
              <th class="r">{{ t('result.col.hoursPerWeek') }}</th>
              <th class="r">{{ t('result.col.people') }}</th>
              <th class="r">{{ t('result.col.unitsWeek') }}</th>
              <th class="r">{{ t('result.col.unitsHour') }}</th>
              <th class="r">{{ t('result.col.needed') }}</th>
              <th v-if="hasCosts" class="r">{{ t('result.col.cost') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="a in r.areas" :key="a.area" :data-area="a.area" :class="{ limit: a.area === r.limit_area }">
              <td>{{ areaName(a.area, lang) }}</td>
              <td class="r num">{{ n(a.minutes, 4) }}</td>
              <td class="r num">{{ n(a.hours_per_unit, 4) }}</td>
              <td class="r num">{{ plain(a.hours_per_week, lang, 2) }}</td>
              <td class="r num">{{ plain(a.headcount, lang, 2) }}</td>
              <td class="r num" data-col="units-week">{{ n(a.units_per_week, 2) }}</td>
              <td class="r num">{{ n(a.units_per_hour, 4) }}</td>
              <td class="r num">{{ n(a.headcount_needed, 1) }}</td>
              <td v-if="hasCosts" class="r num">{{ n(a.cost, 2) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section v-if="ramp.length" :id="ids.ramp" class="panel" :class="{ folded: !fold[ids.ramp] }" aria-labelledby="ramp-heading" data-testid="ramp-section">
      <div class="ph">
        <h3 id="ramp-heading" class="hic"><IconTable class="ic" aria-hidden="true" />{{ t('result.ramp') }}</h3>
        <span class="muted">{{ t('result.rampLead', { weeks: r.ramp_settings.weeks, curve: t(`result.curve.${r.ramp_settings.curve}`), target: plain(r.ramp_settings.target_percent, lang, 2) }, r.ramp_settings.weeks === 1 ? 1 : 2) }}</span>
        <FoldButton v-model:open="fold[ids.ramp]" :controls="`${ids.ramp}-body`" :name="t('result.ramp')" />
      </div>
      <div v-show="fold[ids.ramp]" :id="`${ids.ramp}-body`" class="scroll">
        <table data-testid="ramp">
          <thead>
            <tr>
              <th class="r">{{ t('result.col.week') }}</th>
              <th class="r">{{ t('result.col.efficiency') }}</th>
              <th v-for="a in rampAreas" :key="a" class="r">{{ t('result.col.unitsIn', { area: areaName(a, lang) }) }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="w in ramp" :key="w.week">
              <td class="r">{{ w.week }}</td>
              <td class="r num">{{ n(w.efficiency * 100, 2) }} %</td>
              <td v-for="a in rampAreas" :key="a" class="r num">{{ n(w.areas[a]?.units_per_week, 2) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section :id="ids.material" class="panel" :class="{ folded: !fold[ids.material] }" aria-labelledby="material-heading" data-testid="material-section">
      <div class="ph">
        <h3 id="material-heading" class="hic"><IconTable class="ic" aria-hidden="true" />{{ t('result.material') }}</h3>
        <FoldButton v-model:open="fold[ids.material]" :controls="`${ids.material}-body`" :name="t('result.material')" />
      </div>
      <div v-show="fold[ids.material]" :id="`${ids.material}-body`" class="scroll">
        <table data-testid="material">
          <thead>
            <tr>
              <th>{{ t('result.col.kind') }}</th>
              <th>{{ t('result.col.item') }}</th>
              <th class="r">{{ t('result.col.perUnit') }}</th>
              <th>{{ t('result.col.unit') }}</th>
              <th class="r">{{ t('result.col.perWeek') }}</th>
              <th class="r">{{ t('result.col.waste') }}</th>
              <th>{{ t('result.col.source') }}</th>
              <template v-if="hasCosts">
                <th class="r">{{ t('result.col.price') }}</th>
                <th class="r">{{ t('result.col.cost') }}</th>
              </template>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(m, i) in material" :key="i" :data-item="m.item">
              <td>{{ t(`result.kind.${m.kind}`) }}</td>
              <td>{{ m.item }}</td>
              <td class="r num" data-col="per-unit">{{ n(m.quantity, m.decimals) }}</td>
              <td>{{ m.unit }}</td>
              <td class="r num">{{ m.per_week == null ? '' : n(m.per_week, m.decimals) }}</td>
              <td class="r num">{{ m.waste_percent == null ? '' : `${plain(m.waste_percent, lang, 2)} %` }}</td>
              <td>{{ source(m.source) }}</td>
              <template v-if="hasCosts">
                <td class="r num">{{ n(m.cost_per_unit, 2) }}</td>
                <td class="r num">{{ n(m.cost, 4) }}</td>
              </template>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section :id="ids.lines" class="panel" :class="{ folded: !fold[ids.lines] }" aria-labelledby="lines-heading" data-testid="lines-section">
      <div class="ph">
        <h3 id="lines-heading" class="hic"><IconTable class="ic" aria-hidden="true" />{{ t('result.lines') }}</h3>
        <span class="muted">{{ t('result.allowance', { pct: plain(r.allowance_percent, lang, 2) }) }}</span>
        <FoldButton v-model:open="fold[ids.lines]" :controls="`${ids.lines}-body`" :name="t('result.lines')" />
      </div>
      <div v-show="fold[ids.lines]" :id="`${ids.lines}-body`" class="scroll">
        <table data-testid="lines">
          <thead>
            <tr>
              <th>{{ t('result.col.stage') }}</th>
              <th>{{ t('result.col.area') }}</th>
              <th>{{ t('result.col.step') }}</th>
              <th>{{ t('result.col.driver') }}</th>
              <th class="r">{{ t('result.col.count') }}</th>
              <th class="r">{{ t('result.col.minPer') }}</th>
              <th class="r">{{ t('result.col.minutes') }}</th>
              <th>{{ t('result.col.source') }}</th>
              <template v-if="hasCosts">
                <th class="r">{{ t('result.col.rate') }}</th>
                <th class="r">{{ t('result.col.cost') }}</th>
              </template>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(l, i) in r.lines" :key="i" :data-step="l.step_id">
              <td>{{ stageName(l.stage, lang) }}</td>
              <td>{{ areaName(l.area, lang) }}</td>
              <td>{{ l.one_time ? t('result.oneTime', { step: stepName(l.step, lang) }) : l.crew_percent != null ? t('result.paced', { step: stepName(l.step, lang), v: plain(l.crew_percent, lang, 2) }) : stepName(l.step, lang) }}</td>
              <td>{{ lineDriver(l) }}</td>
              <td class="r num">{{ plain(l.count, lang, 4) }}</td>
              <td class="r num">{{ plain(l.minutes_per_occurrence, lang, 4) }}</td>
              <td class="r num">{{ n(l.minutes, 4) }}</td>
              <td>{{ source(l.source) }}</td>
              <template v-if="hasCosts">
                <td class="r num">{{ n(l.rate, 2) }}</td>
                <td class="r num">{{ n(l.cost, 4) }}</td>
              </template>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section :id="ids.counts" class="panel" :class="{ folded: !fold[ids.counts] }" aria-labelledby="counts-heading" data-testid="counts-section">
      <div class="ph">
        <h3 id="counts-heading" class="hic"><IconTable class="ic" aria-hidden="true" />{{ t('result.drivers') }}</h3>
        <FoldButton v-model:open="fold[ids.counts]" :controls="`${ids.counts}-body`" :name="t('result.drivers')" />
      </div>
      <div v-show="fold[ids.counts]" :id="`${ids.counts}-body`" class="scroll">
        <table data-testid="counts">
          <thead>
            <tr>
              <th>{{ t('result.col.driver') }}</th>
              <th class="r">{{ t('result.col.count') }}</th>
              <th>{{ t('result.col.unit') }}</th>
              <th>{{ t('result.col.source') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in counts" :key="c.key" :data-driver="c.key">
              <td>{{ c.name }}</td>
              <td class="r num">{{ c.value }}</td>
              <td>{{ c.unit }}</td>
              <td>{{ source(c.source) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section v-if="changes.length" class="panel" aria-labelledby="changed-heading" data-testid="differences">
      <div class="ph">
        <h3 id="changed-heading" class="hic"><IconSettings class="ic" aria-hidden="true" />{{ t('result.changed') }}</h3>
      </div>
      <ul class="wl">
        <li v-for="(c, i) in changes" :key="i">
          {{ path(c.name) }}: {{ value(c.before, field(c.name)) }} → {{ value(c.after, field(c.name)) }}<template v-if="c.sample"> · {{ t('result.sampleOwn') }}</template><template v-else-if="c.oneRun"> · {{ t('result.oneRun') }}</template>
        </li>
      </ul>
    </section>

    <details v-if="r.legacy_differences?.length" class="panel">
      <summary class="hic">{{ t('result.legacyDiffs') }}</summary>
      <ul class="wl">
        <li v-for="(d, i) in r.legacy_differences" :key="i">{{ legacyItem(d.item) }}: {{ value(d.legacy) }} → {{ value(d.corrected) }}. {{ d.rule }}</li>
      </ul>
    </details>
  </div>
</template>

<style scoped>
.details { display: flex; flex-direction: column; gap: 20px; padding-top: 28px; padding-bottom: 28px; }
.panel { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 20px; min-width: 0; }
.panel.warn { border-color: var(--warning-line); }
.folded > .ph { margin-bottom: 0; }
.ph { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
.ph h3 { font-size: 17px; font-weight: 700; }
.hic { display: inline-flex; align-items: center; gap: 8px; font-weight: 700; }
.hic :deep(svg) { color: var(--subtle-foreground); }
.muted { color: var(--muted-foreground); font-size: 14px; }
.mread { font-size: 14px; color: var(--muted-foreground); margin: 0 0 8px; max-width: 70ch; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 0; padding: 0; list-style: none; }
.dchip { display: inline-flex; flex-wrap: wrap; gap: 0 6px; align-items: baseline; max-width: 100%; border: 1px solid var(--border-strong); border-radius: 10px; padding: 4px 10px; font-size: 14px; color: var(--muted-foreground); overflow-wrap: anywhere; }
.dchip b { color: var(--foreground); font-weight: 600; }
.wl { margin: 0; padding-left: 20px; font-size: 15px; }
.wl li { margin: 4px 0; overflow-wrap: anywhere; }
.scroll { overflow-x: auto; }
/* See the math lands with the heading below the slim answer bar (44 px), not under it. */
.math-panel { scroll-margin-top: 64px; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th { text-align: left; font-weight: 600; color: var(--muted-foreground); padding: 6px 10px; border-bottom: 1px solid var(--border-strong); white-space: nowrap; }
td { padding: 6px 10px; border-bottom: 1px solid var(--border); vertical-align: top; }
tr.limit td { background: var(--secondary); }
.r { text-align: right; }
details summary { cursor: pointer; min-height: 32px; }
@container (max-width: 700px) { .panel { padding: 14px; border-radius: var(--radius); } details summary { min-height: 44px; } }
</style>

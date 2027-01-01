<script setup lang="ts">
import type { Lang, RunInputs, SavedView, SettingsAnswer } from '@/api'
import type { RunFields } from '@/lib/run'
import {
  IconChevronDown,
  IconClipboardList,
  IconClipboardText,
  IconDeviceFloppy,
  IconEraser,
  IconFileUpload,
  IconPlus,
  IconSettings,
  IconX,
} from '@tabler/icons-vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import CalcLayout from '@/components/calc/CalcLayout.vue'
import GuideHint from '@/components/calc/GuideHint.vue'
import GuideSwitch from '@/components/calc/GuideSwitch.vue'
import SampleNote from '@/components/calc/SampleNote.vue'
import WireGrid from '@/components/harness/WireGrid.vue'
import AreasPanel from '@/components/harness/AreasPanel.vue'
import ExportsPanel from '@/components/harness/ExportsPanel.vue'
import HarnessAnswer from '@/components/harness/HarnessAnswer.vue'
import ResultDetails from '@/components/harness/ResultDetails.vue'
import { api, ApiError, readAsBase64 } from '@/api'
import { useGuide } from '@/composables/useGuide'
import { useUndoNote } from '@/composables/useUndoNote'
import { units } from '@/composables/useUnits'
import { language } from '@/i18n'
import { areaName, productNames } from '@/lib/names'
import { areasFor, blankFields, dropSampleWords, fromInputs, hasList, SAMPLE_CREW, toInputs, unreadable } from '@/lib/run'
import { shopAreas } from '@/lib/simple'
import { lengthUnit } from '@/lib/units'
import { words } from '@/lib/words'
import { methodPickSaved, settingName } from '@/lib/settingWords'
import { isDemo } from '@/session'
import sampleList from '@/sample/sample-control-cabinet.csv?raw'

// The Run screen in the calculator look: the answer leads and updates while the person types (nothing is saved until
// they press Save). Only the wire list is needed; every other field falls back to a default that the result names. A
// new person meets the sample cabinet, shaped like the average cabinet of a published study, with the guide on.
const props = defineProps<{ settings: SettingsAnswer, configurator: boolean }>()
const emit = defineEmits<{ saved: [], settingsChanged: [] }>()

const { t, te, locale } = useI18n()
const guide = useGuide('panel-harness-calculator')
const undoNote = useUndoNote()

const s = computed(() => props.settings.settings)
const runDefaults = computed(() => (s.value.run_defaults?.value ?? {}) as Record<string, any>)
const productTypes = computed(() => productNames(s.value.product_types?.value as Record<string, string> | undefined, locale.value))
const methodWord = (key: string) => (te(`run.methods.${key}`) ? t(`run.methods.${key}`) : words(key))
const labelings = computed(() => Object.keys(s.value.labeling_methods?.value ?? {}))
const cuttings = computed(() => Object.keys(s.value.cutting_methods?.value ?? {}))
const crews = ['learning', 'experienced']
// Each select's choices, with the one it starts on (the default, named), so the drawn box can show the chosen one's
// whole words on a phone (the .wsel box below), where a select cuts a long choice short.
type Choice = { value: string, label: string }
const defaultChoice = (label: string): Choice => ({ value: '', label: t('run.useDefaultIs', { value: label }) })
const methodChoices = (keys: string[], fallback: unknown) => [defaultChoice(methodWord(String(fallback ?? ''))),
  ...keys.map(key => ({ value: key, label: methodWord(key) }))]
const productChoices = computed(() => [defaultChoice(productTypes.value[runDefaults.value.product_type] ?? ''),
  ...Object.entries(productTypes.value).map(([value, label]) => ({ value, label }))])
const labelingChoices = computed(() => methodChoices(labelings.value, runDefaults.value.labeling))
const cuttingChoices = computed(() => methodChoices(cuttings.value, runDefaults.value.cutting))
// The untouched sample carries its own crew (lib/run.ts SAMPLE_CREW), so its blank choice names that crew as the sample's.
const crewChoices = computed(() => sample.value
  ? [{ value: '', label: t('run.sampleIs', { value: methodWord(SAMPLE_CREW) }) }, ...methodChoices(crews, '').slice(1)]
  : methodChoices(crews, runDefaults.value.crew ?? 'learning'))
const chosen = (choices: Choice[], value: string) => choices.find(c => c.value === value)?.label ?? ''

// ----------------------------------------------------------------- the inputs
const fields = ref<RunFields>(blankFields(lengthUnit(units.value)))
const sample = ref(false)
const changes = ref<{ key: string, text: string }[]>([])

const productInEffect = computed(() => fields.value.productType || String(runDefaults.value.product_type ?? ''))
// The untouched sample carries its own method (lib/run.ts SAMPLE_METHOD), so its people fields are that method's areas.
const areas = computed(() => areasFor(s.value, productInEffect.value, sample.value))
const defaultIs = (value: unknown) => t('run.defaultIs', { value })

function loadSampleInto() {
  fields.value = { ...blankFields('ft'), name: t('sample.name'), product: t('sample.product'), description: t('sample.description'), pasted: sampleList }
  changes.value = []
  sample.value = true
  pendingPeople.value = null
}

// The simple first screen's "Open the full planner" fills the planner with its order: its request body read back into
// the fields the way last time's inputs are, so the planner sends that same body. A fill wins over last time's inputs.
// The people typed there go in every shop area's people field, Engineering's left blank: where no product type has a
// method yet there are no people fields, so the number waits and goes in once the method's areas appear (a pick here),
// exactly as a person typing it in each shop area would send it. When the planner held the person's own inputs, the
// undo note brings them back (rule 14), as loading the sample does.
let filled = false
const pendingPeople = ref<string | null>(null)
function placePeople() {
  if (pendingPeople.value === null || !areas.value.length)
    return
  for (const area of shopAreas(s.value, productInEffect.value, sample.value))
    fields.value.headcount[area] = pendingPeople.value
  pendingPeople.value = null
}
watch(areas, placePeople)
function fill(inputs: RunInputs, isSample: boolean, people = '') {
  const saved = snapshot()
  const hadOwn = !sample.value && !isEmpty.value
  filled = true
  fields.value = fromInputs(inputs, lengthUnit(units.value))
  changes.value = []
  sample.value = isSample
  pendingPeople.value = people.trim() ? people : null
  placePeople()
  const same = JSON.stringify(saved.fields) === JSON.stringify(fields.value) && !saved.changes.length && saved.pendingPeople === pendingPeople.value
  if (hadOwn && !same)
    undoNote.show({ text: t('run.filled'), undoLabel: t('run.undoFill'), undo: () => restore(saved), dropOnEdit: true })
}
defineExpose({ fill })

onMounted(async () => {
  const last: Partial<RunInputs> = await api.lastInputs().catch(() => ({}))
  if (filled)
    return
  if (last && last.wire_list?.content) {
    fields.value = fromInputs(last, lengthUnit(units.value))
    // Last time's run was the untouched sample: it is the sample again, which the server checks before it applies.
    sample.value = last.sample === true
  }
  else
    loadSampleInto()
})

// A new list follows the units switch; a list already typed keeps the unit it was typed in.
watch(units, () => {
  if (!hasList(fields.value))
    fields.value.listUnit = lengthUnit(units.value)
})

// ----------------------------------------------------------------- one-run changes (PowerUser and Admin)
const settingChoices = computed(() => Object.entries(s.value).filter(([key]) => key !== 'run_defaults')
  .map(([value, entry]) => ({ value, label: settingName(value, entry) })))
function addChange() {
  const first = settingChoices.value[0]
  if (!first)
    return
  changes.value.push({ key: first.value, text: JSON.stringify(s.value[first.value]!.value, null, 2) })
  edited()
}
function pickChange(index: number, key: string) {
  changes.value[index] = { key, text: JSON.stringify(s.value[key]!.value, null, 2) }
  edited()
}
function removeChange(index: number) {
  changes.value.splice(index, 1)
  edited()
}
function overrides(): Record<string, unknown> | string {
  const out: Record<string, unknown> = {}
  for (const c of changes.value) {
    try {
      out[c.key] = JSON.parse(c.text)
    }
    catch {
      return t('run.badJson', { name: s.value[c.key] ? settingName(c.key, s.value[c.key]!) : '' })
    }
  }
  return out
}

// ----------------------------------------------------------------- the live answer
const view = ref<SavedView | null>(null)
const problems = ref<string[]>([])
const stopped = ref<{ productType: string } | null>(null)
const saving = ref(false)
// The saved result's number while the inputs are unchanged since Save: Save then reads "Saved" and waits for a change,
// and a new language or unit system reloads that saved result instead of working out an unsaved one.
const savedId = ref<number | null>(null)

function readProblems(): string[] {
  const out = unreadable(fields.value).map((key) => {
    const label = key.startsWith('headcount:') ? t('run.people', { area: areaName(key.slice(10), language.value) }) : t(`run.${key}`)
    return t('run.notANumber', { field: label })
  })
  const o = overrides()
  if (typeof o === 'string')
    out.push(o)
  return out
}

let timer: ReturnType<typeof setTimeout> | undefined
let asked = 0
watch([fields, changes], () => {
  savedId.value = null
}, { deep: true, flush: 'sync' })
watch([fields, changes, sample, language, units], () => {
  clearTimeout(timer)
  const found = readProblems()
  if (!hasList(fields.value) || found.length) {
    asked++
    view.value = null
    stopped.value = null
    problems.value = found
    return
  }
  timer = setTimeout(refresh, 300)
}, { deep: true })
onBeforeUnmount(() => clearTimeout(timer))

function failed(error: unknown) {
  view.value = null
  const list = error instanceof ApiError ? error.problems : [String(error)]
  // Known by the server's code, not its words, which come in the page's language.
  stopped.value = error instanceof ApiError && error.problem === 'method-not-set' ? { productType: productInEffect.value } : null
  problems.value = list
}

async function refresh() {
  const mine = ++asked
  const o = overrides()
  if (typeof o === 'string')
    return
  try {
    const answer = savedId.value !== null
      ? await api.result(savedId.value, language.value as Lang, units.value)
      : await api.preview(toInputs(fields.value, o, sample.value), language.value as Lang, units.value)
    if (mine !== asked)
      return
    view.value = answer
    problems.value = []
    stopped.value = null
  }
  catch (error) {
    if (mine === asked)
      failed(error)
  }
}

async function save() {
  if (savedId.value !== null || saving.value || !hasList(fields.value))
    return
  const o = overrides()
  if (typeof o === 'string' || readProblems().length) {
    problems.value = readProblems()
    return
  }
  saving.value = true
  try {
    const saved = await api.run(toInputs(fields.value, o, sample.value), language.value as Lang, units.value)
    asked++
    view.value = saved
    savedId.value = saved.id
    problems.value = []
    toast.success(t('run.saved', { id: saved.id }))
    emit('saved')
  }
  catch (error) {
    failed(error)
  }
  finally {
    saving.value = false
  }
}

// The method stop (spec S1): no product type has a default method. A PowerUser or Admin picks it here, which saves a
// settings version; everyone else is told who sets it. On the public demo the settings stay as they are, so the pick
// is a change for this run only, listed under the changes for this run and marked on the result (D37).
const picking = ref(false)
function pickForThisRun(productType: string, method: string) {
  const at = changes.value.findIndex(c => c.key === 'method_by_product')
  let base = s.value.method_by_product?.value ?? {}
  if (at >= 0) {
    try {
      base = JSON.parse(changes.value[at]!.text)
    }
    catch {}
  }
  const change = { key: 'method_by_product', text: JSON.stringify({ ...(base as object), [productType]: method }, null, 2) }
  if (at >= 0)
    changes.value[at] = change
  else
    changes.value.push(change)
  edited()
}
async function pickMethod(method: 'formboard' | 'point_to_point') {
  if (!stopped.value)
    return
  if (isDemo.value) {
    pickForThisRun(stopped.value.productType, method)
    return
  }
  picking.value = true
  try {
    const current = { ...(s.value.method_by_product?.value ?? {}) }
    current[stopped.value.productType] = method
    // The note is saved in English and read in the page's language (lib/settingWords.ts versionNote).
    const stored = (s.value.product_types?.value as Record<string, string> | undefined)?.[stopped.value.productType]
    const answer = await api.saveSettings({ method_by_product: { value: current } },
      methodPickSaved(stored ?? words(stopped.value.productType), method))
    toast.success(t('settings.saved', { id: answer.version }))
    emit('settingsChanged')
    stopped.value = null
    await nextTick()
    await refresh()
  }
  catch (error) {
    toast.error(error instanceof ApiError ? error.problems.join(' ') : String(error))
  }
  finally {
    picking.value = false
  }
}

// ----------------------------------------------------------------- the guide (rule 13)
const hint = computed(() => {
  if (sample.value)
    return t('guideHint.sample')
  if (!hasList(fields.value))
    return t('guideHint.list')
  if (stopped.value)
    return props.configurator ? t('guideHint.method') : t('guideHint.methodAsk')
  if (problems.value.length)
    return t('guideHint.fix')
  return view.value?.id ? t('guideHint.saved') : t('guideHint.done')
})
const listIsNext = computed(() => guide.isOn.value && !sample.value && !hasList(fields.value))

// ----------------------------------------------------------------- edits, the sample and clearing (rules 14, 15)
// Any change, one value included, makes the inputs the person's own.
function edited() {
  sample.value = false
  undoNote.edited()
}
// A new wire list is no longer the sample's, so the sample's name, product and description go with it (lib/run.ts
// dropSampleWords); words the person typed stay.
function listEdited() {
  fields.value = dropSampleWords(fields.value)
  edited()
}
// The grid sends the list it now holds as text (a cell changed, a block pasted, a whole list pasted): it is the
// person's own list from then on, typed, so a file chosen before gives way to it.
const gridList = computed(() => (fields.value.file
  ? { format: fields.value.file.format, content: fields.value.file.content }
  : fields.value.pasted ? { format: 'text' as const, content: fields.value.pasted } : null))
const grid = ref<InstanceType<typeof WireGrid> | null>(null)
function gridEdited(text: string) {
  fields.value.file = null
  fields.value.pasted = text
  listEdited()
}
function snapshot() {
  return { fields: JSON.parse(JSON.stringify(fields.value)) as RunFields, changes: changes.value.map(c => ({ ...c })), sample: sample.value, pendingPeople: pendingPeople.value }
}
function restore(saved: ReturnType<typeof snapshot>) {
  fields.value = saved.fields
  changes.value = saved.changes
  sample.value = saved.sample
  pendingPeople.value = saved.pendingPeople
}
const isEmpty = computed(() => {
  const f = fields.value
  return !hasList(f) && !f.name && !f.product && !f.description && !f.productType && !f.demand && !f.planYear && !f.elevations && !f.jumpers
    && !f.labeling && !f.cutting && !f.crew && !f.jobUnits && !Object.values(f.headcount).some(v => v.trim()) && !changes.value.length
})

function loadSample() {
  const saved = snapshot()
  const hadOwn = !sample.value && !isEmpty.value
  loadSampleInto()
  if (hadOwn)
    undoNote.show({ text: t('run.sampleLoaded'), undoLabel: t('run.undoSample'), undo: () => restore(saved), dropOnEdit: true })
}

function startOwn() {
  const saved = snapshot()
  const wasSample = sample.value
  fields.value = blankFields(lengthUnit(units.value))
  changes.value = []
  sample.value = false
  pendingPeople.value = null
  if (!wasSample)
    undoNote.show({ text: t('run.cleared'), undoLabel: t('run.undoClear'), undo: () => restore(saved), dropOnEdit: true })
  nextTick(() => grid.value?.focus())
}

// Clearing the person's own inputs asks first, in the bar itself; "Keep editing" takes the focus.
const asking = ref(false)
const clearButton = ref<HTMLButtonElement | null>(null)
const keepButton = ref<HTMLButtonElement | null>(null)
async function askClear() {
  asking.value = true
  await nextTick()
  keepButton.value?.focus()
}
async function keepEditing() {
  asking.value = false
  await nextTick()
  clearButton.value?.focus()
}
function confirmClear() {
  asking.value = false
  startOwn()
}
function questionLeft(event: FocusEvent) {
  if (!(event.currentTarget as HTMLElement).contains(event.relatedTarget as Node | null))
    asking.value = false
}

// ----------------------------------------------------------------- the wire list file
async function onFile(event: Event) {
  const input = event.target as HTMLInputElement
  const chosen = input.files?.[0]
  if (!chosen)
    return
  const xlsx = /\.xlsx$/i.test(chosen.name)
  fields.value.file = { name: chosen.name, format: xlsx ? 'xlsx' : 'text', content: xlsx ? await readAsBase64(chosen) : await chosen.text() }
  input.value = ''
  listEdited()
}
function dropFile() {
  fields.value.file = null
  edited()
}
</script>

<template>
  <div class="@container">
    <div class="shell-wrap gbar">
      <GuideSwitch :on="guide.isOn.value" @toggle="guide.toggle" />
      <button v-if="sample" type="button" class="obtn" data-testid="start-own" @click="startOwn">
        <IconEraser class="ic" aria-hidden="true" />{{ t('run.startOwn') }}
      </button>
      <template v-else>
        <button type="button" class="obtn" data-testid="load-sample" @click="loadSample">
          <IconClipboardText class="ic" aria-hidden="true" />{{ t('run.loadSample') }}
        </button>
        <button v-if="!isEmpty && !asking" ref="clearButton" type="button" class="obtn" data-testid="clear" @click="askClear">
          <IconEraser class="ic" aria-hidden="true" />{{ t('run.clear') }}
        </button>
        <span
          v-if="asking"
          class="conf"
          role="alertdialog"
          aria-labelledby="run-clear-question"
          data-testid="clear-question"
          @focusout="questionLeft"
          @keydown.escape="keepEditing"
        >
          <span id="run-clear-question">{{ t('run.clearQuestion') }}</span>
          <button type="button" class="obtn danger" data-testid="clear-yes" @click="confirmClear">{{ t('run.clear') }}</button>
          <button ref="keepButton" type="button" class="obtn" data-testid="clear-keep" @click="keepEditing">{{ t('run.keepEditing') }}</button>
        </span>
      </template>
    </div>

    <CalcLayout>
      <template #answer>
        <HarnessAnswer :view="view" :empty="!view && problems.length ? problems[0] : t('answer.empty')" math-id="run-math">
          <template #note>
            <SampleNote :sample="sample" :source="t('sample.source')" />
          </template>
          <template #actions>
            <button v-if="view" type="button" class="obtn" :disabled="saving || savedId !== null" data-testid="save" @click="save">
              <IconDeviceFloppy class="ic" aria-hidden="true" />{{ savedId !== null ? t('run.savedButton') : t('run.save') }}
            </button>
          </template>
        </HarnessAnswer>
        <ExportsPanel v-if="view && view.id !== null" :id="view.id" />
      </template>

      <template #inputs>
        <form class="panel" data-testid="run-form" aria-labelledby="run-heading" @submit.prevent="save">
          <div class="ph">
            <h2 id="run-heading" class="hic"><IconClipboardList class="ic" aria-hidden="true" />{{ t('run.title') }}</h2>
          </div>
          <GuideHint v-if="guide.isOn.value" id="run-guide" :text="hint" />
          <p class="legend">{{ t('run.legend') }}</p>

          <div class="f wide" :class="{ next: listIsNext }">
            <span id="run-list-label" class="flabel">{{ t('run.wireList') }}<i aria-hidden="true">*</i></span>
            <p v-if="fields.file" class="filel" data-testid="file-chosen">
              <IconFileUpload class="ic" aria-hidden="true" />{{ t('run.fileChosen', { name: fields.file.name }) }}
              <button type="button" class="obtn" @click="dropFile">{{ t('run.clearFile') }}</button>
            </p>
            <WireGrid
              ref="grid"
              :list="gridList"
              labelled-by="run-list-label"
              :described-by="listIsNext ? 'run-guide' : 'run-list-hint'"
              data-testid="wire-list"
              @edit="gridEdited"
            />
            <span id="run-list-hint" class="hintline">{{ t('run.wireListHint') }}</span>
            <div class="listbar">
              <label class="obtn file">
                <IconFileUpload class="ic" aria-hidden="true" />{{ t('run.file') }}
                <input type="file" accept=".csv,.txt,.tsv,.xlsx" class="sr-only" data-testid="wire-file" @change="onFile">
              </label>
              <div class="f inline">
                <label for="run-list-unit">{{ t('run.listUnit') }}</label>
                <select id="run-list-unit" v-model="fields.listUnit" @change="edited">
                  <option value="ft">{{ t('run.feet') }}</option>
                  <option value="m">{{ t('run.meters') }}</option>
                </select>
              </div>
            </div>
          </div>

          <div class="fields">
            <div class="f wide">
              <label for="run-name">{{ t('run.name') }}</label>
              <input id="run-name" v-model="fields.name" maxlength="200" :placeholder="t('run.nameHint')" @input="edited">
            </div>
            <div class="f wide">
              <label for="run-what">{{ t('run.what') }}</label>
              <input id="run-what" v-model="fields.product" maxlength="120" :placeholder="t('run.whatHint')" @input="edited">
            </div>
            <div class="f wide">
              <label for="run-description">{{ t('run.description') }}</label>
              <input id="run-description" v-model="fields.description" maxlength="240" @input="edited">
            </div>
            <div class="f span-narrow">
              <label for="run-product">{{ t('run.productType') }}</label>
              <span class="wsel">
                <select id="run-product" v-model="fields.productType" @change="edited">
                  <option v-for="c in productChoices" :key="c.value" :value="c.value">{{ c.label }}</option>
                </select>
                <span class="wsel-shown" aria-hidden="true"><span data-select-text>{{ chosen(productChoices, fields.productType) }}</span><IconChevronDown class="ic" /></span>
              </span>
            </div>
            <div class="f">
              <label for="run-demand">{{ t('run.demand') }}</label>
              <input id="run-demand" v-model="fields.demand" inputmode="decimal" :placeholder="defaultIs(runDefaults.demand ?? 1)" @input="edited">
            </div>
            <div class="f">
              <label for="run-year">{{ t('run.planYear') }}</label>
              <input id="run-year" v-model="fields.planYear" inputmode="numeric" :placeholder="defaultIs(settings.current_year)" @input="edited">
            </div>
            <div v-for="area in areas" :key="area" class="f">
              <label :for="`run-people-${area}`">{{ t('run.people', { area: areaName(area, language) }) }}</label>
              <input :id="`run-people-${area}`" v-model="fields.headcount[area]" inputmode="decimal" :placeholder="defaultIs(runDefaults.headcount ?? 1)" @input="edited">
            </div>
            <div class="f span-narrow">
              <label for="run-elevations">{{ t('run.elevations') }}</label>
              <input id="run-elevations" v-model="fields.elevations" inputmode="decimal" :placeholder="t('run.fromList')" @input="edited">
            </div>
            <div class="f span-narrow">
              <label for="run-jumpers">{{ t('run.jumpers') }}</label>
              <input id="run-jumpers" v-model="fields.jumpers" inputmode="decimal" :placeholder="t('run.fromList')" @input="edited">
            </div>
            <div class="f">
              <label for="run-labeling">{{ t('run.labeling') }}</label>
              <span class="wsel">
                <select id="run-labeling" v-model="fields.labeling" @change="edited">
                  <option v-for="c in labelingChoices" :key="c.value" :value="c.value">{{ c.label }}</option>
                </select>
                <span class="wsel-shown" aria-hidden="true"><span data-select-text>{{ chosen(labelingChoices, fields.labeling) }}</span><IconChevronDown class="ic" /></span>
              </span>
            </div>
            <div class="f">
              <label for="run-cutting">{{ t('run.cutting') }}</label>
              <span class="wsel">
                <select id="run-cutting" v-model="fields.cutting" @change="edited">
                  <option v-for="c in cuttingChoices" :key="c.value" :value="c.value">{{ c.label }}</option>
                </select>
                <span class="wsel-shown" aria-hidden="true"><span data-select-text>{{ chosen(cuttingChoices, fields.cutting) }}</span><IconChevronDown class="ic" /></span>
              </span>
            </div>
            <div class="f">
              <label for="run-crew">{{ t('run.crew') }}</label>
              <span class="wsel">
                <select id="run-crew" v-model="fields.crew" @change="edited">
                  <option v-for="c in crewChoices" :key="c.value" :value="c.value">{{ c.label }}</option>
                </select>
                <span class="wsel-shown" aria-hidden="true"><span data-select-text>{{ chosen(crewChoices, fields.crew) }}</span><IconChevronDown class="ic" /></span>
              </span>
            </div>
            <div class="f">
              <label for="run-job-units">{{ t('run.jobUnits') }}</label>
              <input id="run-job-units" v-model="fields.jobUnits" inputmode="numeric" :placeholder="defaultIs(runDefaults.job_units ?? 1)" aria-describedby="run-job-units-hint" @input="edited">
              <span id="run-job-units-hint" class="hintline">{{ t('run.jobUnitsHint') }}</span>
            </div>
          </div>

          <fieldset v-if="configurator" class="group" data-testid="one-run">
            <legend class="hic"><IconSettings class="ic" aria-hidden="true" />{{ t('run.oneRun.title') }}</legend>
            <p class="legend">{{ t('run.oneRun.hint') }}</p>
            <div v-for="(change, index) in changes" :key="index" class="orow">
              <div class="f">
                <label :for="`one-key-${index}`">{{ t('run.oneRun.setting') }}</label>
                <span class="wsel">
                  <select :id="`one-key-${index}`" :value="change.key" @change="pickChange(index, ($event.target as HTMLSelectElement).value)">
                    <option v-for="o in settingChoices" :key="o.value" :value="o.value">{{ o.label }}</option>
                  </select>
                  <span class="wsel-shown" aria-hidden="true"><span data-select-text>{{ chosen(settingChoices, change.key) }}</span><IconChevronDown class="ic" /></span>
                </span>
              </div>
              <div class="f">
                <label :for="`one-value-${index}`">{{ t('run.oneRun.value') }}</label>
                <textarea :id="`one-value-${index}`" v-model="change.text" rows="3" class="list" @input="edited" />
              </div>
              <button type="button" class="ibtn" :aria-label="t('run.oneRun.remove', { n: index + 1 })" @click="removeChange(index)">
                <IconX class="ic" aria-hidden="true" />
              </button>
            </div>
            <button type="button" class="obtn self-start" data-testid="add-change" @click="addChange">
              <IconPlus class="ic" aria-hidden="true" />{{ t('run.oneRun.add') }}
            </button>
          </fieldset>

          <div v-if="problems.length" role="alert" class="problem" data-testid="problems">
            <p>{{ t('run.problems') }}</p>
            <ul>
              <li v-for="problem in problems" :key="problem">{{ problem }}</li>
            </ul>
            <div v-if="stopped" class="pick" data-testid="method-pick">
              <template v-if="configurator">
                <p>{{ t(isDemo ? 'run.pickMethodDemo' : 'run.pickMethod', { product: productTypes[stopped.productType] ?? words(stopped.productType) }) }}</p>
                <div class="acts">
                  <button type="button" class="obtn" :disabled="picking" data-method="formboard" @click="pickMethod('formboard')">{{ methodWord('formboard') }}</button>
                  <button type="button" class="obtn" :disabled="picking" data-method="point_to_point" @click="pickMethod('point_to_point')">{{ methodWord('point_to_point') }}</button>
                </div>
              </template>
              <p v-else>{{ t('run.askForMethod') }}</p>
            </div>
          </div>
        </form>
      </template>

      <template #side>
        <AreasPanel :view="view" />
      </template>

      <div v-if="view" class="shell-wrap">
        <ResultDetails :view="view" math-id="run-math" :product-types="productTypes" />
      </div>
    </CalcLayout>
  </div>
</template>

<style scoped>
.gbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; padding-block: 12px 4px; }
.conf { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 8px; min-height: 44px; max-width: 100%; font-size: 14px; font-weight: 600; color: var(--foreground); border: 1px solid var(--warning-line); background: var(--warning-soft); border-radius: 12px; padding: 4px 4px 4px 12px; }
.conf .obtn { min-height: 36px; }
.obtn.danger { border-color: var(--warning); color: var(--warning); }
.panel { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 20px; min-width: 0; }
.ph { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
.ph h2 { font-size: 17px; font-weight: 700; }
.hic { display: inline-flex; align-items: center; gap: 8px; font-weight: 700; }
.hic :deep(svg) { color: var(--subtle-foreground); }
.legend { font-size: 14px; color: var(--subtle-foreground); margin: 2px 0 12px; }
.fields { display: grid; grid-template-columns: repeat(auto-fill, minmax(10.5rem, 1fr)); gap: 10px 12px; margin: 14px 0 8px; }
.f { display: flex; flex-direction: column; justify-content: flex-end; min-width: 0; }
.f.wide { grid-column: 1 / -1; }
.f label { font-size: 14px; font-weight: 500; color: var(--muted-foreground); margin-bottom: 4px; line-height: 1.3; }
.f label i { color: var(--warning); font-style: normal; margin-left: 2px; }
.f input, .f select { width: 100%; height: 42px; border: 1px solid var(--input); border-radius: 9px; background: var(--card); padding: 0 10px; font-size: 16px; color: var(--foreground); min-width: 0; }
.f input[inputmode] { text-align: right; }
.f input::placeholder { color: var(--subtle-foreground); }
.f input:hover, .f select:hover { border-color: var(--subtle-foreground); }
.f input:focus, .f select:focus { outline: 2px solid var(--ring); outline-offset: 2px; border-color: var(--ring); }
.f.next :deep(.wg-box) { border-left: 4px solid var(--chart-1); border-radius: 8px; }
.flabel { font-size: 14px; font-weight: 500; color: var(--muted-foreground); margin-bottom: 4px; line-height: 1.3; }
.flabel i { color: var(--warning); font-style: normal; margin-left: 2px; }
.hintline { font-size: 13px; color: var(--subtle-foreground); margin-top: 4px; }
.listbar { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 8px 12px; margin-top: 8px; }
.file { position: relative; }
.f.inline { flex-direction: row; align-items: center; gap: 8px; }
.f.inline label { margin: 0; }
.f.inline select { width: auto; }
/* A select drawn over its own box (.wsel-shown): on a wide page the select shows as it is and the box is not drawn. */
.wsel { position: relative; display: block; min-width: 0; }
.wsel-shown { display: none; }
.filel { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 15px; margin: 0; }
.group { display: flex; flex-direction: column; gap: 6px; border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px 14px; margin-top: 14px; min-width: 0; }
.group legend { padding: 0 6px; font-size: 15px; }
.orow { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr) auto; gap: 10px; align-items: end; margin-bottom: 8px; }
.problem { margin: 12px 0 0; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--warning-line); background: var(--warning-soft); color: var(--foreground); font-size: 15px; }
.problem p { margin: 0 0 4px; font-weight: 600; }
.problem ul { margin: 0; padding-left: 20px; }
.pick { margin-top: 10px; }
.acts { display: flex; flex-wrap: wrap; gap: 8px; }
@container (max-width: 700px) {
  .panel { padding: 14px; border-radius: var(--radius); }
  .fields { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  /* The product type's names and its default are the longest choice on the form, and "De la lista de cables" the
     longest hint in a number box: give each the whole row, so it shows whole. */
  .fields > .span-narrow { grid-column: 1 / -1; }
  /* A phone's select cuts a long choice short ("Por defecto (Arc…"), so each takes the whole row and its box shows
     the chosen words whole, wrapping when they need more than a line; the select lies over the box, transparent,
     so a tap opens the browser's own list and the keyboard and a screen reader still work the select. */
  .fields > .f:has(> .wsel) { grid-column: 1 / -1; }
  .wsel-shown { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-height: 44px; padding: 10px; border: 1px solid var(--input); border-radius: 9px; background: var(--card); font-size: 16px; line-height: 1.3; color: var(--foreground); }
  .wsel-shown > span { min-width: 0; overflow-wrap: anywhere; }
  .f .wsel select { position: absolute; inset: 0; height: 100%; opacity: 0; cursor: pointer; }
  .wsel:hover .wsel-shown { border-color: var(--subtle-foreground); }
  .wsel select:focus-visible + .wsel-shown { outline: 2px solid var(--ring); outline-offset: 2px; border-color: var(--ring); }
  .orow { grid-template-columns: minmax(0, 1fr) auto; }
  .orow > .f:nth-child(2) { grid-column: 1; }
  .gbar { gap: 8px; padding-block: 8px 0; }
  /* A phone's tap targets are at least 44 px tall and its text at least 14 px. */
  .conf .obtn { min-height: 44px; }
  .f input, .f select { height: 44px; }
  .hintline { font-size: 14px; }
}
</style>

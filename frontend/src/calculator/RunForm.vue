<script setup lang="ts">
import type { SavedView, SettingsAnswer } from './types'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import Field from '@/components/shared/Field.vue'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { call, readAsBase64 } from './api'
import NativeSelect from './NativeSelect.vue'
import { isConfigurator } from './session'

const props = defineProps<{ settings: SettingsAnswer }>()
const emit = defineEmits<{ saved: [view: SavedView] }>()
const { t, te } = useI18n()

const values = (key: string) => (props.settings.settings[key]?.value ?? {}) as Record<string, unknown>
const productTypes = computed(() => Object.entries(values('product_types')).map(([value, label]) => ({ value, label: String(label) })))
const areas = computed(() => Object.keys(values('hours_per_week')))
const methodLabel = (key: string) => (te(`run.methods.${key}`) ? t(`run.methods.${key}`) : key)
const labelings = computed(() => Object.keys(values('labeling_methods')).map(value => ({ value, label: methodLabel(value) })))
const cuttings = computed(() => Object.keys(values('cutting_methods')).map(value => ({ value, label: methodLabel(value) })))

const name = ref('')
const productType = ref('')
const demand = ref<string | number>('')
const planYear = ref<string | number>(props.settings.current_year)
const headcount = ref<Record<string, string | number>>({})
const elevations = ref<string | number>('')
const jumpers = ref<string | number>('')
const labeling = ref('')
const cutting = ref('')
const lengthUnit = ref<'ft' | 'm'>('ft')
const pasted = ref('')
const file = ref<{ name: string, format: 'text' | 'xlsx', content: string } | null>(null)
const overrides = ref<{ key: string, text: string }[]>([])
const busy = ref(false)

const overrideChoices = computed(() => Object.entries(props.settings.settings).map(([value, s]) => ({ value, label: s.name })))

function asNumber(value: string | number): number | null {
  if (value === '' || value == null)
    return null
  const n = Number(value)
  return Number.isFinite(n) ? n : null
}

onMounted(async () => {
  productType.value = productTypes.value[0]?.value ?? ''
  labeling.value = labelings.value[0]?.value ?? ''
  cutting.value = cuttings.value[0]?.value ?? ''
  const last: Record<string, any> = await call<Record<string, any>>('GET', '/last-inputs').catch(() => ({}))
  if (!last || !last.name)
    return
  name.value = last.name
  productType.value = last.product_type ?? productType.value
  demand.value = last.demand ?? ''
  planYear.value = last.plan_year ?? planYear.value
  headcount.value = Object.fromEntries(Object.entries(last.headcount ?? {}).map(([k, v]) => [k, (v ?? '') as string | number]))
  elevations.value = last.estimated_elevations ?? ''
  jumpers.value = last.estimated_jumpers ?? ''
  labeling.value = last.labeling ?? labeling.value
  cutting.value = last.cutting ?? cutting.value
  lengthUnit.value = last.length_unit === 'm' ? 'm' : 'ft'
  const list = last.wire_list ?? {}
  if (list.filename)
    file.value = { name: list.filename, format: list.format, content: list.content }
  else
    pasted.value = list.content ?? ''
  toast(t('run.restored'))
})

async function onFile(event: Event) {
  const chosen = (event.target as HTMLInputElement).files?.[0]
  if (!chosen)
    return
  const xlsx = /\.xlsx$/i.test(chosen.name)
  file.value = {
    name: chosen.name,
    format: xlsx ? 'xlsx' : 'text',
    content: xlsx ? await readAsBase64(chosen) : await chosen.text(),
  }
}

async function submit() {
  const missing = [
    [name.value.trim(), t('run.name')],
    [productType.value, t('run.productType')],
    [labeling.value, t('run.labeling')],
    [cutting.value, t('run.cutting')],
    [file.value?.content || pasted.value.trim(), t('run.wireList')],
  ].filter(([value]) => !value).map(([, label]) => label)
  if (missing.length) {
    toast.error(t('run.missing', { field: missing.join(', ') }))
    return
  }
  const changes: Record<string, unknown> = {}
  for (const o of overrides.value) {
    try {
      changes[o.key] = JSON.parse(o.text)
    }
    catch {
      toast.error(t('run.badJson', { name: props.settings.settings[o.key]?.name ?? o.key }))
      return
    }
  }
  busy.value = true
  try {
    const view = await call<SavedView>('POST', '/runs', {
      name: name.value.trim(),
      product_type: productType.value,
      demand: asNumber(demand.value),
      plan_year: asNumber(planYear.value),
      headcount: Object.fromEntries(areas.value.map(area => [area, asNumber(headcount.value[area] ?? '')])),
      estimated_elevations: asNumber(elevations.value),
      estimated_jumpers: asNumber(jumpers.value),
      labeling: labeling.value,
      cutting: cutting.value,
      length_unit: lengthUnit.value,
      wire_list: file.value
        ? { format: file.value.format, content: file.value.content, filename: file.value.name }
        : { format: 'text', content: pasted.value, filename: '' },
      overrides: changes,
    })
    emit('saved', view)
  }
  catch (error) {
    toast.error((error as Error).message)
  }
  finally {
    busy.value = false
  }
}

function addOverride() {
  const first = overrideChoices.value[0]
  if (first)
    overrides.value.push({ key: first.value, text: JSON.stringify(props.settings.settings[first.value]!.value) })
}

function pickOverride(index: number, key: string) {
  overrides.value[index] = { key, text: JSON.stringify(props.settings.settings[key]?.value ?? null) }
}
</script>

<template>
  <Card>
    <CardContent>
      <form class="flex flex-col gap-4" @submit.prevent="submit">
        <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Field v-slot="{ id }" :label="t('run.name')">
            <Input :id="id" v-model="name" data-testid="run-name" />
          </Field>
          <Field v-slot="{ id }" :label="t('run.productType')">
            <NativeSelect :id="id" v-model="productType" :options="productTypes" data-testid="product-type" />
          </Field>
          <Field v-slot="{ id }" :label="t('run.demand')">
            <Input :id="id" v-model="demand" type="number" min="0" step="any" data-testid="demand" />
          </Field>
          <Field v-slot="{ id }" :label="t('run.planYear')">
            <Input :id="id" v-model="planYear" type="number" step="1" data-testid="plan-year" />
          </Field>
          <Field v-for="area in areas" :key="area" v-slot="{ id }" :label="t('run.headcount', { area })">
            <Input :id="id" v-model="headcount[area]" type="number" min="0" step="any" :data-testid="`headcount-${area}`" />
          </Field>
          <Field v-slot="{ id }" :label="`${t('run.elevations')} (${t('run.optional')})`">
            <Input :id="id" v-model="elevations" type="number" min="0" step="any" data-testid="elevations" />
          </Field>
          <Field v-slot="{ id }" :label="`${t('run.jumpers')} (${t('run.optional')})`">
            <Input :id="id" v-model="jumpers" type="number" min="0" step="any" data-testid="jumpers" />
          </Field>
          <Field v-slot="{ id }" :label="t('run.labeling')">
            <NativeSelect :id="id" v-model="labeling" :options="labelings" data-testid="labeling" />
          </Field>
          <Field v-slot="{ id }" :label="t('run.cutting')">
            <NativeSelect :id="id" v-model="cutting" :options="cuttings" data-testid="cutting" />
          </Field>
        </div>

        <div class="flex flex-col gap-2">
          <div class="flex flex-wrap items-center gap-3">
            <span class="text-label font-medium">{{ t('run.wireList') }}</span>
            <ToggleGroup v-model="lengthUnit" type="single" variant="outline" size="sm" :aria-label="t('run.lengthUnit')">
              <ToggleGroupItem value="ft">
                {{ t('run.feet') }}
              </ToggleGroupItem>
              <ToggleGroupItem value="m">
                {{ t('run.meters') }}
              </ToggleGroupItem>
            </ToggleGroup>
            <label class="cursor-pointer text-body text-primary underline">
              {{ t('run.file') }}
              <input type="file" accept=".csv,.txt,.tsv,.xlsx" class="sr-only" data-testid="wire-file" @change="onFile">
            </label>
          </div>
          <p class="text-label text-muted-foreground">
            {{ t('run.wireListHint') }}
          </p>
          <div v-if="file" class="flex items-center gap-2 text-body">
            <span data-testid="file-chosen">{{ t('run.fileChosen', { name: file.name }) }}</span>
            <Button type="button" variant="ghost" size="sm" @click="file = null">
              {{ t('run.clearFile') }}
            </Button>
          </div>
          <textarea
            v-else
            v-model="pasted"
            :aria-label="t('run.wireList')"
            data-testid="wire-text"
            rows="8"
            class="w-full rounded-md border border-input bg-card px-2.5 py-1 font-mono text-label outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
          />
        </div>

        <div v-if="isConfigurator" class="flex flex-col gap-2">
          <span class="text-label font-medium">{{ t('run.overrides') }}</span>
          <p class="text-label text-muted-foreground">
            {{ t('run.overridesHint') }}
          </p>
          <div v-for="(o, index) in overrides" :key="index" class="grid items-end gap-2 sm:grid-cols-[16rem_1fr_auto]">
            <Field v-slot="{ id }" :label="t('run.overrideSetting')">
              <NativeSelect :id="id" :model-value="o.key" :options="overrideChoices" @update:model-value="pickOverride(index, $event!)" />
            </Field>
            <Field v-slot="{ id }" :label="t('run.overrideValue')">
              <Input :id="id" v-model="o.text" class="font-mono" />
            </Field>
            <Button type="button" variant="ghost" @click="overrides.splice(index, 1)">
              {{ t('run.remove') }}
            </Button>
          </div>
          <div>
            <Button type="button" @click="addOverride">
              {{ t('run.addOverride') }}
            </Button>
          </div>
        </div>

        <div>
          <Button type="submit" variant="primary" :disabled="busy" data-testid="calculate">
            {{ busy ? t('run.calculating') : t('run.calculate') }}
          </Button>
        </div>
      </form>
    </CardContent>
  </Card>
</template>

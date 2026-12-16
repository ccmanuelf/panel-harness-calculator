<script setup lang="ts">
import type { ColDef } from 'ag-grid-community'
import type { SavedView, Warning } from './types'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import ChartCanvas from '@/components/shared/ChartCanvas.vue'
import DataGrid from '@/components/shared/DataGrid.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { numberColumn } from '@/design-system/grid-theme.js'
import { download } from './api'
import { compact, length, money, num, when } from './format'

const props = defineProps<{ view: SavedView }>()
const { t } = useI18n()

const unit = ref<'ft' | 'm'>('ft')
const r = computed(() => props.view.result)
const showsCost = computed(() => r.value.total_cost !== undefined)

const areaRows = computed(() => r.value.areas.map(a => ({ id: a.area, ...a, limit: a.area === r.value.limit_area })))
const areaColumns = computed<ColDef[]>(() => [
  { field: 'area', headerName: t('result.columns.area'), flex: 1, minWidth: 120 },
  { field: 'hours_per_unit', headerName: t('result.columns.hoursPerUnit'), ...numberColumn(4) },
  { field: 'hours_per_week', headerName: t('result.columns.hoursPerWeek'), ...numberColumn(1) },
  { field: 'headcount', headerName: t('result.columns.headcount'), ...numberColumn(1) },
  { field: 'headcount_needed', headerName: t('result.columns.needed'), ...numberColumn(1) },
  { field: 'units_per_week', headerName: t('result.columns.unitsWeek'), ...numberColumn(2) },
  { field: 'units_per_hour', headerName: t('result.columns.unitsHour'), ...numberColumn(4) },
  ...(showsCost.value ? [{ field: 'cost', headerName: t('result.columns.cost'), ...numberColumn(2) }] : []),
])

const lineRows = computed(() => r.value.lines.map((l, i) => ({ id: i, ...l })))
const lineColumns = computed<ColDef[]>(() => [
  { field: 'step', headerName: t('result.columns.step'), flex: 1, minWidth: 160 },
  { field: 'stage', headerName: t('result.columns.stage') },
  { field: 'area', headerName: t('result.columns.area') },
  { field: 'driver', headerName: t('result.columns.driver') },
  { field: 'count', headerName: t('result.columns.count'), ...numberColumn(2) },
  { field: 'minutes_per_occurrence', headerName: t('result.columns.minPer'), ...numberColumn(4) },
  { field: 'minutes', headerName: t('result.columns.minutes'), ...numberColumn(4) },
  { field: 'source', headerName: t('result.columns.source') },
  ...(showsCost.value
    ? [{ field: 'rate', headerName: t('result.columns.rate'), ...numberColumn(2) }, { field: 'cost', headerName: t('result.columns.cost'), ...numberColumn(4) }]
    : []),
])

const driverRows = computed(() => Object.entries(r.value.drivers).map(([key, d]) => ({
  id: key,
  key,
  value: key === 'cable_ft' ? length(d.value, unit.value) : d.value,
  unit: key === 'cable_ft' ? unit.value : '',
  source: d.source,
  note: d.note,
})))
const driverColumns = computed<ColDef[]>(() => [
  { field: 'key', headerName: t('result.columns.driver') },
  { field: 'value', headerName: t('result.columns.value'), ...numberColumn(4) },
  { field: 'unit', headerName: t('result.columns.unit') },
  { field: 'source', headerName: t('result.columns.source') },
  { field: 'note', headerName: t('result.columns.note'), flex: 1, minWidth: 160 },
])

// Wire is kept in feet; the switch shows it in meters too. Everything else keeps its own unit.
const materialRows = computed(() => r.value.material.map((m, i) => {
  const wire = m.kind === 'wire' && m.unit === 'ft'
  return {
    id: i,
    ...m,
    unit: wire ? unit.value : m.unit,
    quantity: wire ? length(m.quantity, unit.value) : m.quantity,
    per_week: wire ? length(m.per_week, unit.value) : m.per_week,
  }
}))
const materialColumns = computed<ColDef[]>(() => [
  { field: 'item', headerName: t('result.columns.item'), flex: 1, minWidth: 160 },
  { field: 'quantity', headerName: t('result.columns.quantity'), ...numberColumn(4) },
  { field: 'per_week', headerName: t('result.columns.perWeek'), ...numberColumn(4) },
  { field: 'unit', headerName: t('result.columns.unit') },
  { field: 'source', headerName: t('result.columns.source') },
  ...(showsCost.value ? [{ field: 'cost', headerName: t('result.columns.cost'), ...numberColumn(4) }] : []),
])

const rampArea = computed(() => r.value.limit_area ?? r.value.areas.find(a => a.area !== 'Engineering')?.area ?? '')
const rampRows = computed(() => r.value.ramp.map(w => ({
  id: w.week,
  week: w.week,
  efficiency: w.efficiency * 100,
  units: w.areas[rampArea.value]?.units_per_week ?? null,
  needed: w.areas[rampArea.value]?.headcount_needed ?? null,
})))
const rampColumns = computed<ColDef[]>(() => [
  { field: 'week', headerName: t('result.columns.week'), ...numberColumn(0) },
  { field: 'efficiency', headerName: `${t('result.columns.efficiency')} %`, ...numberColumn(2) },
  { field: 'units', headerName: t('result.columns.unitsWeek'), ...numberColumn(2) },
  { field: 'needed', headerName: t('result.columns.needed'), ...numberColumn(1) },
])
const selectedWeek = ref<number | null>(null)

const warnings = computed(() => r.value.warnings.map(w => (typeof w === 'string' ? { message: w } as Warning : w)))

async function save(kind: string) {
  try {
    await download(`/results/${props.view.id}/export/${kind}?units=${unit.value}`)
  }
  catch (error) {
    toast.error(t('result.exportFailed', { message: (error as Error).message }))
  }
}
</script>

<template>
  <div class="flex flex-col gap-4" data-testid="result">
    <Card>
      <CardContent class="flex flex-col gap-2">
        <h2 class="text-heading-compact" data-testid="result-title">
          {{ t('result.title', { id: view.id, name: view.name }) }}
        </h2>
        <p class="text-label text-muted-foreground">
          {{ t('result.meta', { when: when(view.created_at), who: view.created_by, version: view.settings_version, app: view.app_version }) }}
        </p>
        <div class="flex flex-wrap items-center gap-2">
          <StatusChip chip :tone="r.mode === 'legacy' ? 'warning' : 'neutral'" :label="r.mode === 'legacy' ? t('result.legacy') : t('result.corrected')" />
          <span class="text-body">{{ t('result.method', { method: r.method }) }}</span>
          <StatusChip
            chip
            data-testid="limit"
            :tone="r.limit_area ? 'warning' : 'neutral'"
            :label="r.limit_area ? t('result.limit', { area: r.limit_area }) : t('result.noLimit')"
          />
        </div>
        <p class="text-body" data-testid="per-unit">
          {{ t('result.perUnit', { minutes: num(r.total_minutes, 4), hours: num(r.total_hours, 4) }) }}
        </p>
        <p v-if="showsCost" class="text-body" data-testid="total-cost">
          {{ t('result.cost', { cost: money(r.total_cost) }) }}
        </p>
        <div class="flex flex-wrap items-center gap-2">
          <span class="text-label">{{ t('result.showIn') }}</span>
          <ToggleGroup v-model="unit" type="single" variant="outline" size="sm" :aria-label="t('result.showIn')">
            <ToggleGroupItem value="ft">
              {{ t('run.feet') }}
            </ToggleGroupItem>
            <ToggleGroupItem value="m">
              {{ t('run.meters') }}
            </ToggleGroupItem>
          </ToggleGroup>
          <span class="ml-auto text-label">{{ t('result.exports') }}</span>
          <Button v-for="kind in ['csv', 'xlsx', 'pdf', 'json']" :key="kind" size="sm" :data-testid="`export-${kind}`" @click="save(kind)">
            {{ kind.toUpperCase() }}
          </Button>
        </div>
      </CardContent>
    </Card>

    <section class="flex flex-col gap-2">
      <h3 class="text-heading-compact">
        {{ t('result.warnings') }}
      </h3>
      <p v-if="!warnings.length" class="text-body text-muted-foreground">
        {{ t('result.noWarnings') }}
      </p>
      <ul v-else class="flex flex-col gap-1" data-testid="warnings">
        <li v-for="(w, i) in warnings" :key="i" class="flex gap-2 text-body">
          <StatusChip tone="warning" :label="w.row ? t('result.row', { row: w.row }) : '—'" />
          <span>{{ w.message }}</span>
        </li>
      </ul>
      <template v-if="r.ignored_rows.length">
        <h4 class="text-label font-medium">
          {{ t('result.ignored') }}
        </h4>
        <ul class="flex flex-col gap-1 text-body" data-testid="ignored">
          <li v-for="(g, i) in r.ignored_rows" :key="i">
            {{ g.to_row ? t('result.rows', { from: g.row, to: g.to_row }) : t('result.row', { row: g.row }) }}: {{ g.reason }}
          </li>
        </ul>
      </template>
    </section>

    <section class="flex flex-col gap-2">
      <h3 class="text-heading-compact">
        {{ t('result.capacity') }}
      </h3>
      <DataGrid :rows="areaRows" :columns="areaColumns" />
    </section>

    <section class="flex flex-col gap-2">
      <h3 class="text-heading-compact">
        {{ t('result.ramp') }}
      </h3>
      <div class="grid items-start gap-4 lg:grid-cols-2">
        <DataGrid :rows="rampRows" :columns="rampColumns" :selected-id="selectedWeek" @select="selectedWeek = $event === null ? null : Number($event)" />
        <Card v-if="rampRows.some(w => w.units !== null)">
          <CardContent>
            <ChartCanvas
              :labels="rampRows.map(w => `${t('result.columns.week')} ${w.week}`)"
              :series="[{ label: t('result.rampArea', { area: rampArea }), data: rampRows.map(w => w.units ?? 0), role: 'main' }]"
              :selected-index="selectedWeek === null ? null : selectedWeek - 1"
              :axis-label="t('result.columns.unitsWeek')"
              :ariaLabel="t('result.rampArea', { area: rampArea })"
              @pick="selectedWeek = $event + 1"
            />
          </CardContent>
        </Card>
      </div>
    </section>

    <section class="flex flex-col gap-2">
      <h3 class="text-heading-compact">
        {{ t('result.lines') }}
      </h3>
      <DataGrid :rows="lineRows" :columns="lineColumns" />
    </section>

    <section class="flex flex-col gap-2">
      <h3 class="text-heading-compact">
        {{ t('result.material') }}
      </h3>
      <DataGrid :rows="materialRows" :columns="materialColumns" />
    </section>

    <section class="flex flex-col gap-2">
      <h3 class="text-heading-compact">
        {{ t('result.drivers') }}
      </h3>
      <DataGrid :rows="driverRows" :columns="driverColumns" />
    </section>

    <section class="flex flex-col gap-2">
      <h3 class="text-heading-compact">
        {{ t('result.changed') }}
      </h3>
      <p v-if="!view.differs_from_default.length" class="text-body text-muted-foreground">
        {{ t('result.noChanges') }}
      </p>
      <ul v-else class="flex flex-col gap-1 text-body" data-testid="differences">
        <li v-for="d in view.differs_from_default" :key="d.key">
          <span class="font-medium">{{ d.name }}</span>: {{ compact(d.value) }}
          <span class="text-muted-foreground">({{ t('result.columns.default') }}: {{ compact(d.default) }})</span>
          <StatusChip v-if="d.one_run" tone="warning" :label="t('result.oneRun')" />
        </li>
      </ul>
    </section>

    <section v-if="r.legacy_differences.length" class="flex flex-col gap-2">
      <h3 class="text-heading-compact">
        {{ t('result.legacyDiffs') }}
      </h3>
      <ul class="flex flex-col gap-1 text-body" data-testid="legacy-differences">
        <li v-for="(d, i) in r.legacy_differences" :key="i">
          <span class="font-medium">{{ d.item }}</span>:
          {{ t('result.columns.legacyValue') }} {{ compact(d.legacy) }},
          {{ t('result.columns.correctedValue') }} {{ compact(d.corrected) }}.
          <span class="text-muted-foreground">{{ d.rule }}</span>
        </li>
      </ul>
    </section>
  </div>
</template>

<script setup lang="ts">
import type { CellFocusedEvent, CellValueChangedEvent, ColDef, GridApi, GridOptions, GridReadyEvent, SelectionChangedEvent } from 'ag-grid-community'
import type { ColumnKey, Mark, WireTable } from '@/lib/wiregrid'
import { IconColumns, IconPlus, IconTrash } from '@tabler/icons-vue'
import { AllCommunityModule, ModuleRegistry } from 'ag-grid-community'
import { AgGridVue } from 'ag-grid-vue3'
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, ApiError } from '@/api'
import { gridDefaults, gridTheme } from '@/design-system/grid-theme.js'
import { addRow, blankTable, cellOf, COLUMN_KEYS, hasRows, isWholeList, OPTIONAL, pasteBlock, removeRow, REQUIRED, serialize, withCell } from '@/lib/wiregrid'

ModuleRegistry.registerModules([AllCommunityModule])

// The wire list as an editable grid (SPEC AC27). The server reads the list the person pasted, typed or chose as a
// file, exactly as a run reads it, and sends every row back as text with the cells to check; the grid shows them.
// A change in a cell, or a block pasted over cells, writes the whole table back as tab-separated text (lib/wiregrid.ts
// serialize), which goes to the run as any pasted list does. A pasted whole list (its first line a header) goes to the
// run as it was pasted. So a list nobody edits reaches the run unchanged, and an edit reaches it as the one cell
// changed. AG Grid Community has no clipboard of its own (that is an Enterprise module), so a paste is read here.
const props = defineProps<{
  // What the run sends: the pasted text, or the chosen file. null while the person has no list yet.
  list: { format: 'text' | 'xlsx', content: string } | null
  // The label and the words that describe the grid (the hint line), for a screen reader.
  labelledBy?: string
  describedBy?: string
}>()
const emit = defineEmits<{ edit: [text: string] }>()

const { t, locale } = useI18n()

const table = shallowRef<WireTable>(blankTable())
const marks = shallowRef<Mark[]>([])
// Why the grid can't show the list's rows: the list itself can't be read (the run's answer names why), or the reading
// did not come back (a busy demo, no connection), when the grid keeps the rows it had.
const failed = ref<'' | 'unreadable' | 'notNow'>('')
// While a pasted list can't be read the grid shows no rows and takes no edit, so a cell typed there can't replace the
// person's list; a new paste, a file or Start my own clears it.
const locked = computed(() => failed.value === 'unreadable')
const reading = ref(false)
const more = ref(false)
const selected = ref<number | null>(null)
// The text of the grid's own last edit: the server's reading of it brings the marks, and the grid keeps its own rows
// (a row added at the end, blank, is one the server's reading leaves off).
let ours: string | null = null

// ----------------------------------------------------------------- reading the list on the server
let timer: ReturnType<typeof setTimeout> | undefined
let asked = 0
let last = ''
watch(() => props.list, (list) => {
  // The screen hands a new object for the same list when another field changes: nothing to read again.
  const key = list ? `${list.format}:${list.content}` : ''
  if (key === last && asked)
    return
  last = key
  clearTimeout(timer)
  const mine = ++asked
  if (!list || !list.content.trim()) {
    if (ours === null || !list)
      table.value = blankTable()
    marks.value = []
    failed.value = ''
    reading.value = false
    return
  }
  reading.value = true
  timer = setTimeout(async () => {
    try {
      const answer = await api.wireList(list)
      if (mine !== asked)
        return
      if (list.format !== 'text' || list.content !== ours)
        table.value = { header: answer.header, columns: answer.columns, rows: answer.rows.length ? answer.rows : [[]] }
      marks.value = answer.marks
      failed.value = ''
    }
    catch (error) {
      if (mine !== asked)
        return
      marks.value = []
      if (!(error instanceof ApiError && error.status === 422)) {
        failed.value = 'notNow'
        return
      }
      // The run's own answer names the same stop; the grid says only that it can't show the rows.
      if (list.content !== ours) {
        failed.value = 'unreadable'
        table.value = blankTable()
      }
    }
    finally {
      if (mine === asked)
        reading.value = false
    }
  }, 250)
}, { immediate: true })
onBeforeUnmount(() => clearTimeout(timer))

function changed(next: WireTable) {
  table.value = next
  const text = hasRows(next) ? serialize(next) : ''
  ours = text
  emit('edit', text)
}

// ----------------------------------------------------------------- the grid
const shownKeys = computed<ColumnKey[]>(() => (more.value ? COLUMN_KEYS : [...REQUIRED]))
const columnName = (key: ColumnKey) => t(`wireGrid.columns.${key}`)
const markOf = computed(() => new Map(marks.value.map(m => [`${m.row - 1}:${m.column}`, m])))
const reasonOf = (m: Mark) => t(`wireGrid.problem.${m.problem}`, { column: columnName(m.column) })

const columns = computed<ColDef[]>(() => [
  {
    colId: 'row',
    headerName: t('wireGrid.row'),
    valueGetter: p => (p.data?.id ?? 0) + 1,
    pinned: 'left' as const,
    // The grid unpins columns that leave a phone too little room to scroll; these two stay pinned (SPEC AC27).
    lockPinned: true,
    editable: false,
    width: 64,
    cellClass: 'wg-num',
  },
  ...shownKeys.value.map((key): ColDef => ({
    colId: key,
    field: key,
    headerName: columnName(key),
    editable: () => !locked.value,
    ...(key === 'from_device'
      // Narrow enough that with Row it leaves a phone room to scroll; a long header wraps instead of cutting off.
      ? { pinned: 'left' as const, lockPinned: true, width: 140, wrapHeaderText: true, autoHeaderHeight: true }
      : {}),
    minWidth: 112,
    cellClass: ['qty', 'route_inside', 'route_outside', 'gauge'].includes(key) ? 'wg-numeric' : undefined,
    cellClassRules: { 'wg-bad': p => markOf.value.has(`${p.node?.rowIndex}:${key}`) },
    tooltipValueGetter: (p) => {
      const m = markOf.value.get(`${p.node?.rowIndex}:${key}`)
      return m ? reasonOf(m) : undefined
    },
  })),
])
const rowData = computed(() => table.value.rows.map((_, i) => ({
  id: i,
  ...Object.fromEntries(COLUMN_KEYS.map(key => [key, cellOf(table.value, i, key)])),
})))

// The approved grid theme with its header at 14 px, the smallest text a phone shows (SPEC AC24).
const theme = gridTheme.withParams({ headerFontSize: 14 })
const options = { ...gridDefaults, theme, defaultColDef: { sortable: false, resizable: true, suppressMovable: true }, tooltipShowDelay: 300,
  // Every column is drawn, so a column shown by More columns is there to read and type in at once.
  suppressColumnVirtualisation: true } as GridOptions
// Rows 44 px tall on a phone, where each cell is a tap target (SPEC AC24); the approved 32 px elsewhere.
const phoneQuery = typeof matchMedia === 'function' ? matchMedia('(max-width: 599px)') : null
const phone = ref(phoneQuery?.matches ?? false)
const onPhone = (event: MediaQueryListEvent) => { phone.value = event.matches }
phoneQuery?.addEventListener('change', onPhone)
onBeforeUnmount(() => phoneQuery?.removeEventListener('change', onPhone))
const rowHeight = computed(() => (phone.value ? 44 : 32))
const height = computed(() => `${36 + rowHeight.value * Math.min(Math.max(table.value.rows.length, 3), 10) + 18}px`)

let grid: GridApi | undefined
function onReady(event: GridReadyEvent) {
  grid = event.api
}
// A cell's red mark and its row number are worked out when the cell is drawn, so new marks draw the cells again.
watch([marks, table], () => grid?.refreshCells({ force: true }), { flush: 'post' })
function onCellChanged(event: CellValueChangedEvent) {
  const key = event.colDef.colId as ColumnKey
  const value = event.newValue === null || event.newValue === undefined ? '' : String(event.newValue)
  if (value === cellOf(table.value, event.rowIndex ?? 0, key))
    return
  changed(withCell(table.value, event.rowIndex ?? 0, key, value))
}
function onSelection(event: SelectionChangedEvent) {
  const node = event.api.getSelectedNodes()[0]
  selected.value = node?.rowIndex ?? null
}
let focused: { row: number, key: ColumnKey } | null = null
function onFocus(event: CellFocusedEvent) {
  const id = typeof event.column === 'string' ? event.column : event.column?.getColId()
  focused = event.rowIndex === null || event.rowIndex === undefined || !id || id === 'row'
    ? null
    : { row: event.rowIndex, key: id as ColumnKey }
}

// ----------------------------------------------------------------- paste, rows and columns
// A whole list (its first line a header) replaces the list as pasted; a block of cells goes in from the focused cell,
// across the columns shown, adding rows as needed. Typing a single line into a cell being edited stays the browser's.
function onPaste(event: ClipboardEvent) {
  const text = event.clipboardData?.getData('text/plain') ?? ''
  const editing = (event.target as HTMLElement | null)?.closest('input, textarea')
  if (!text || (editing && !/[\t\n]/.test(text.replace(/\r?\n$/, ''))))
    return
  event.preventDefault()
  event.stopPropagation()
  grid?.stopEditing(true)
  if (isWholeList(text)) {
    ours = null
    emit('edit', text)
    return
  }
  if (locked.value)
    return
  const at = focused ?? { row: 0, key: shownKeys.value[0]! }
  changed(pasteBlock(table.value, at.row, shownKeys.value, at.key, text))
}
function add() {
  if (locked.value)
    return
  table.value = addRow(table.value)
}
function remove() {
  if (selected.value === null)
    return
  const row = selected.value
  selected.value = null
  changed(removeRow(table.value, row))
}
function show(m: Mark) {
  if (OPTIONAL.includes(m.column as never))
    more.value = true
  requestAnimationFrame(() => {
    grid?.ensureIndexVisible(m.row - 1)
    grid?.ensureColumnVisible(m.column)
    grid?.setFocusedCell(m.row - 1, m.column)
  })
}
// Into the first cell, as a text box would take the focus (Start my own).
function focus() {
  grid?.ensureIndexVisible(0)
  grid?.setFocusedCell(0, shownKeys.value[0]!)
}
defineExpose({ focus })

const shownMarks = computed(() => marks.value.slice(0, 8))
const rowCount = computed(() => table.value.rows.filter(cells => cells.some(c => c.trim())).length)
</script>

<template>
  <div class="wg" data-testid="wire-grid" :data-rows="rowCount" @paste.capture="onPaste">
    <div class="wg-bar">
      <span class="wg-count" data-testid="wire-grid-count">{{ reading ? t('wireGrid.reading') : t('wireGrid.rows', { n: rowCount }, rowCount) }}</span>
      <button type="button" class="obtn" data-testid="wire-grid-more" :aria-pressed="more" @click="more = !more">
        <IconColumns class="ic" aria-hidden="true" />{{ more ? t('wireGrid.fewer') : t('wireGrid.more') }}
      </button>
      <button type="button" class="obtn" data-testid="wire-grid-add" :disabled="locked" @click="add">
        <IconPlus class="ic" aria-hidden="true" />{{ t('wireGrid.add') }}
      </button>
      <button type="button" class="obtn" data-testid="wire-grid-remove" :disabled="selected === null" @click="remove">
        <IconTrash class="ic" aria-hidden="true" />{{ selected === null ? t('wireGrid.removeNone') : t('wireGrid.remove', { n: selected + 1 }) }}
      </button>
    </div>
    <div class="wg-box" role="group" :style="{ height }" :aria-labelledby="labelledBy" :aria-describedby="describedBy">
      <!-- AG Grid reads its own text once, so a language change builds the grid again. -->
      <AgGridVue
        :key="locale"
        v-bind="options"
        class="wg-grid"
        :row-data="rowData"
        :column-defs="columns"
        :row-height="rowHeight"
        :get-row-id="(p: { data: { id: number } }) => String(p.data.id)"
        :locale-text="{ noRowsToShow: t('grid.noRows') }"
        @grid-ready="onReady"
        @cell-value-changed="onCellChanged"
        @selection-changed="onSelection"
        @cell-focused="onFocus"
      />
    </div>
    <p v-if="failed" class="wg-failed" data-testid="wire-grid-failed">{{ t(failed === 'unreadable' ? 'wireGrid.failed' : 'wireGrid.notNow') }}</p>
    <div v-if="marks.length" class="wg-marks" data-testid="wire-grid-marks">
      <p>{{ t('wireGrid.marks', { n: marks.length }, marks.length) }}</p>
      <ul>
        <li v-for="m in shownMarks" :key="`${m.row}:${m.column}`">
          <button type="button" class="wg-mark" data-testid="wire-grid-mark" @click="show(m)">
            {{ t('wireGrid.markLine', { row: m.row, column: columnName(m.column), reason: reasonOf(m) }) }}
          </button>
        </li>
      </ul>
      <p v-if="marks.length > shownMarks.length" class="wg-rest">{{ t('wireGrid.moreMarks', { n: marks.length - shownMarks.length }) }}</p>
    </div>
  </div>
</template>

<style scoped>
.wg { display: flex; flex-direction: column; gap: 8px; min-width: 0; }
.wg-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.wg-count { font-size: 14px; font-weight: 600; color: var(--muted-foreground); margin-right: auto; }
.wg-box { min-width: 0; width: 100%; overflow-x: auto; }
.wg-grid { width: 100%; height: 100%; }
.wg :deep(.wg-num) { color: var(--subtle-foreground); font-variant-numeric: tabular-nums; }
.wg :deep(.wg-numeric) { font-variant-numeric: tabular-nums; }
/* A cell to check: red edge and tint, with its reason in the tooltip and in the list under the grid. */
.wg :deep(.wg-bad) { background: var(--destructive-soft); box-shadow: inset 0 0 0 2px var(--destructive); }
.wg-failed { margin: 0; font-size: 14px; color: var(--muted-foreground); }
.wg-marks { border: 1px solid var(--destructive); background: var(--destructive-soft); border-radius: 10px; padding: 8px 12px; font-size: 14px; color: var(--foreground); }
.wg-marks p { margin: 0 0 4px; font-weight: 600; }
.wg-marks ul { margin: 0; padding: 0; list-style: none; }
.wg-mark { display: block; width: 100%; min-height: 44px; text-align: left; background: none; border: 0; padding: 4px 0; font-size: 14px; color: var(--foreground); text-decoration: underline; cursor: pointer; }
.wg-mark:focus-visible { outline: 2px solid var(--ring); outline-offset: 2px; }
.wg-marks .wg-rest { font-weight: 400; margin: 4px 0 0; }
</style>

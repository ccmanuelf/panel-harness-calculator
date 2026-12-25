// Visual standard, batch 3: AG Grid theme. Approved by Manuel, 2026-11-03.
// Its colors come from the batch 1 tokens (tokens.css), so light and dark follow the .dark class with no
// second theme. For AG Grid Community 36 (Theming API). Rows are fixed at 32px (rule 4), 44px on a phone (Manuel,
// 2026-12-25: "Yes, 44 px"), where every row and cell is a tap target (SPEC AC24).
import { themeQuartz } from 'ag-grid-community'
import { computed, ref } from 'vue'

export const gridTheme = themeQuartz.withParams({
  // Type: Source Sans 3 at 14px in cells, 13px semibold headers (since 2026-12-19, the calculator look). AG Grid
  // needs the font stack written out.
  fontFamily: "'Source Sans 3', ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif",
  fontSize: 14,
  headerFontSize: 13,
  headerFontWeight: 600,

  // Density (rule 4): 32px rows, 36px header, 12px cell padding.
  rowHeight: 32,
  headerHeight: 36,
  spacing: 6,
  cellHorizontalPadding: 12,

  // Color, all from the tokens.
  backgroundColor: 'var(--card)',
  foregroundColor: 'var(--foreground)',
  headerBackgroundColor: 'var(--secondary)',
  headerTextColor: 'var(--muted-foreground)',
  chromeBackgroundColor: 'var(--secondary)',
  oddRowBackgroundColor: 'var(--card)',          // no zebra stripes; row lines instead
  rowHoverColor: 'var(--accent)',
  selectedRowBackgroundColor: 'var(--primary-soft)', // rule 1: the selected row
  accentColor: 'var(--primary)',                 // checkboxes, focus, column move hints
  borderColor: 'var(--border)',
  inputBorder: { color: 'var(--input)' },        // cell editors use the field outline
  inputFocusBorder: { color: 'var(--ring)' },

  // Shape: the grid is a card (8px), controls inside it are 6px.
  wrapperBorderRadius: 8,
  borderRadius: 6,
  wrapperBorder: true,
  rowBorder: true,
  columnBorder: false,
  headerColumnBorder: false,

  browserColorScheme: 'inherit',
})

// Grid options every grid starts from (rules 4, 5 and 7).
export const gridDefaults = {
  theme: gridTheme,
  rowHeight: 32,
  defaultColDef: { sortable: true, resizable: true, suppressMovable: true },
  rowSelection: { mode: 'singleRow', checkboxes: false, enableClickSelection: true }, // a row click selects; the chart follows
  singleClickEdit: true,
  stopEditingWhenCellsLoseFocus: true,
  animateRows: false,
}

// On a phone (under 600px wide) rows are 44px, the size of every other tap target there; elsewhere 32px. A grid binds
// gridOptionsNow, which follows the screen's width as it changes.
const phoneQuery = typeof matchMedia === 'function' ? matchMedia('(max-width: 599px)') : null
const onPhone = ref(phoneQuery?.matches ?? false)
phoneQuery?.addEventListener('change', (event) => { onPhone.value = event.matches })
export const gridRowPx = computed(() => (onPhone.value ? 44 : 32))
export const gridOptionsNow = computed(() => ({ ...gridDefaults, rowHeight: gridRowPx.value }))

// Rule 5: size every column to its content except the one flexible text column (marked flex: 1).
export function autoSizeFor(columnDefs) {
  return { type: 'fitCellContents', colIds: columnDefs.filter((c) => !c.flex).map((c) => c.colId || c.field) }
}

// Number columns: right-aligned with tabular figures. Use as { field: 'hours', ...numberColumn(1) }.
export const numberColumn = (digits = 0) => ({
  type: 'rightAligned', // AG Grid's own right-aligned type; grid-theme.css adds tabular figures
  valueFormatter: (p) => (p.value == null ? '' : Number(p.value).toFixed(digits)),
})

// Editable cells get a light tint so the user can see what they can change.
export const editableColumn = { editable: true, cellClassRules: { 'ds-editable': () => true } }

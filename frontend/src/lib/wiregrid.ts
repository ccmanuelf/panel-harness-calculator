// The wire list as an editable grid. The server reads the list (POST /api/wire-list, backend/app/engine/wirelist.py
// table_of) exactly as a run reads it and sends back every row's cells as text; the grid shows them, and an edit
// writes the whole table back as tab-separated text, which the run then reads as it reads any pasted list. So the grid
// holds no reading rules of its own: a list goes in unchanged until a cell changes, and after an edit the server
// reads every cell it read before as it was (tests/fixtures/wire-grid.json, checked by both sides).

/** The columns a run reads, in the grid's order: the five the list needs first, then the others. */
export const REQUIRED = ['from_device', 'to_device', 'gauge', 'qty', 'route_inside'] as const
export const OPTIONAL = ['from_point', 'from_terminal', 'to_point', 'to_terminal', 'color', 'route_outside', 'group', 'sub_bundle', 'level'] as const
export type ColumnKey = typeof REQUIRED[number] | typeof OPTIONAL[number]
export const COLUMN_KEYS: ColumnKey[] = [...REQUIRED, ...OPTIONAL]

/** The headers the server takes for each column (wirelist.COLUMNS; the fixture holds both equal): the English names,
 * then the Spanish the Spanish page shows. The first is the one the grid writes when a typed cell needs a column the
 * list did not have. */
export const HEADERS: Record<ColumnKey, string[]> = {
  from_device: ['from device', 'from', 'dispositivo de origen', 'origen'],
  from_point: ['from point', 'punto de origen'],
  from_terminal: ['from terminal type', 'from terminal', 'terminal de origen', 'tipo de terminal de origen'],
  to_device: ['to device', 'to', 'dispositivo de destino', 'destino'],
  to_point: ['to point', 'punto de destino'],
  to_terminal: ['to terminal type', 'to terminal', 'terminal de destino', 'tipo de terminal de destino'],
  gauge: ['gauge', 'awg', 'calibre'],
  color: ['color'],
  qty: ['qty', 'quantity', 'cantidad', 'cant'],
  route_inside: ['route inside', 'inside', 'ruta dentro', 'ruta interior'],
  route_outside: ['route outside', 'outside', 'ruta fuera', 'ruta exterior'],
  group: ['group', 'grupo'],
  sub_bundle: ['sub-bundle', 'sub bundle', 'subbundle', 'submazo', 'sub-mazo', 'ramal'],
  level: ['level', 'nivel'],
}

export type Problem = 'not_a_number' | 'ambiguous' | 'negative' | 'no_gauge' | 'no_devices' | 'qty_zero'
/** A cell to check: its row as the server numbers it (1 is the first line under the header), its column and why. */
export interface Mark { row: number, column: ColumnKey, problem: Problem }

/** The list as the server read it: the header's cells, each known column's place in them, and every row's cells. */
export interface WireTable {
  header: string[]
  columns: Partial<Record<ColumnKey, number>>
  rows: string[][]
}
export interface WireTableAnswer extends WireTable { missing: ColumnKey[], marks: Mark[] }

/** The empty grid a new list starts in: every column's header and a few rows to type in. */
export function blankTable(rows = 3): WireTable {
  const header = COLUMN_KEYS.map(key => capitalize(HEADERS[key][0]!))
  return { header, columns: Object.fromEntries(COLUMN_KEYS.map((key, i) => [key, i])), rows: Array.from({ length: rows }, () => []) }
}

const capitalize = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

/** A header as the server compares it: underscores as spaces, trimmed, lower case, one space between words. */
export const norm = (header: string) => header.replace(/_/g, ' ').trim().toLowerCase().split(/\s+/).filter(Boolean).join(' ')

export function cellOf(table: WireTable, row: number, key: ColumnKey): string {
  const at = table.columns[key]
  return at === undefined ? '' : (table.rows[row]?.[at] ?? '')
}

/** The table with one cell changed; a column the list did not have is added to the header first. */
export function withCell(table: WireTable, row: number, key: ColumnKey, value: string): WireTable {
  let { header, columns } = table
  let at = columns[key]
  if (at === undefined) {
    if (!value)
      return table
    // Past every cell a row holds: a row can have cells beyond the header (a filled column with no name), and the
    // new column must not take theirs.
    at = Math.max(header.length, ...table.rows.map(r => r.length))
    header = [...header, ...Array.from({ length: at - header.length }, () => '')]
    header = [...header, capitalize(HEADERS[key][0]!)]
    columns = { ...columns, [key]: at }
  }
  const rows = table.rows.map(r => [...r])
  while (rows.length <= row)
    rows.push([])
  const cells = rows[row]!
  while (cells.length <= at)
    cells.push('')
  cells[at] = value
  return { header, columns, rows }
}

export const addRow = (table: WireTable): WireTable => ({ ...table, rows: [...table.rows, []] })
export const removeRow = (table: WireTable, row: number): WireTable => ({ ...table, rows: table.rows.filter((_, i) => i !== row) })

/** A copied block of cells (a spreadsheet copies tab-separated lines), one array per line; the last line break off. */
export function splitBlock(text: string): string[][] {
  const lines = text.replace(/\r\n?/g, '\n').replace(/\n$/, '').split('\n')
  return lines.map(line => line.split('\t'))
}

/** A copied block placed from one cell, across the columns in the order the grid shows them; rows are added as
 * needed, and cells past the last column shown are left out. */
export function pasteBlock(table: WireTable, row: number, keys: ColumnKey[], from: ColumnKey, text: string): WireTable {
  const start = Math.max(0, keys.indexOf(from))
  let out = table
  splitBlock(text).forEach((cells, r) => {
    cells.forEach((cell, c) => {
      const key = keys[start + c]
      if (key)
        out = withCell(out, row + r, key, cell)
    })
  })
  return out
}

/** Whether pasted text starts with a header row, so it is a whole list rather than a block of cells: at least two of
 * its first line's cells name a column (tab-separated when the line has a tab, else comma-separated). */
export function isWholeList(text: string): boolean {
  const first = text.replace(/^\uFEFF/, '').split(/\r?\n/, 1)[0] ?? ''
  // A CSV header may quote its names ("From device").
  const cells = first.split(first.includes('\t') ? '\t' : ',').map(cell => norm(cell.trim().replace(/^"(.*)"$/, '$1')))
  const names = new Set(Object.values(HEADERS).flat())
  return cells.filter(cell => names.has(cell)).length >= 2
}

const quoted = (cell: string) => (/[\t"\n\r]/.test(cell) ? `"${cell.replace(/"/g, '""')}"` : cell)

/**
 * The table as the text a run reads: tab-separated, the header first, a cell holding a tab, quote or line break in
 * quotes, a blank row as an empty line. A header cell's line break becomes a space (the server reads a header the same
 * either way) and a one-cell header gets an empty second one, so the first line always holds a tab and the server
 * reads the text as tab-separated.
 */
export function serialize(table: WireTable): string {
  const header = table.header.map(h => h.replace(/[\r\n]+/g, ' '))
  while (header.length < 2)
    header.push('')
  const lines = [header.map(quoted).join('\t'), ...table.rows.map(cells => (cells.every(c => c === '') ? '' : cells.map(quoted).join('\t')))]
  return `${lines.join('\n')}\n`
}

/** Whether a table holds anything typed beneath its header. */
export const hasRows = (table: WireTable) => table.rows.some(cells => cells.some(c => c.trim()))

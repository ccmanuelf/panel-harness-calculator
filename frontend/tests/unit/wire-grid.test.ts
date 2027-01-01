// @vitest-environment node
import type { ColumnKey, WireTable } from '@/lib/wiregrid'
import { createHash } from 'node:crypto'
import { describe, expect, it } from 'vitest'
import { blankTable, cellOf, COLUMN_KEYS, HEADERS, hasRows, isWholeList, pasteBlock, removeRow, REQUIRED, serialize, splitBlock, withCell } from '@/lib/wiregrid'
import sampleList from '@/sample/sample-control-cabinet.csv?raw'
import fixture from '../fixtures/wire-grid.json'

// The wire-list grid's page side (SPEC AC27). The server's reading of each list is in the fixture (backend/tests/
// test_wire_grid.py holds it equal to the server's own); here the page writes each table back as text, and the server's
// test reads that text as a run does. So both sides are checked against one file, and neither holds the other's reading rules beyond the header list the fixture
// keeps equal.

type Case = { name: string, table?: WireTable, from?: string | null, edits?: [number, ColumnKey, string][], text?: string, text_sha256?: string }
const cases = fixture.cases as unknown as Case[]
const named = (name: string) => cases.find(c => c.name === name)!
const sha = (text: string) => createHash('sha256').update(text, 'utf8').digest('hex')

function tableOf(c: Case): WireTable {
  if (!c.edits)
    return c.table!
  let t = c.from === null ? blankTable() : tableOf(named(c.from!))
  for (const [row, key, value] of c.edits)
    t = withCell(t, row - 1, key, value)
  return t
}

describe('the grid writes a list back as the text the run reads', () => {
  it('takes the headers the server takes', () => {
    expect(HEADERS).toEqual(fixture.headers)
    expect(COLUMN_KEYS.slice(0, 5)).toEqual([...REQUIRED])
  })

  it.each(cases.map(c => [c.name, c] as const))('%s', (_name, c) => {
    const text = serialize(tableOf(c))
    if (c.text_sha256)
      expect(sha(text)).toBe(c.text_sha256)
    else
      expect(text).toBe(c.text)
  })

  it('quotes a cell holding a tab, a quote or a line break, and writes a blank row as an empty line', () => {
    const t: WireTable = { header: ['From', 'To'], columns: { from_device: 0, to_device: 1 }, rows: [['a\tb', 'say "hi"'], [], ['two\nlines', '']] }
    expect(serialize(t)).toBe('From\tTo\n"a\tb"\t"say ""hi"""\n\n"two\nlines"\t\n')
  })

  it('keeps the first line tab-separated, so the server reads the text as tabs', () => {
    expect(serialize({ header: ['From\ndevice'], columns: { from_device: 0 }, rows: [['A']] })).toBe('From device\t\nA\n')
  })
})

describe('a change in the grid', () => {
  const sample = named('the sample cabinet').table!

  it('changes the one cell, and adds a column the list did not have, under the name the server reads', () => {
    const t = withCell(sample, 36, 'gauge', '')
    expect(cellOf(t, 36, 'gauge')).toBe('')
    expect(t.rows.filter((r, i) => i !== 36)).toEqual(sample.rows.filter((r, i) => i !== 36))
    const edge = named('short headers, quotes, a tab and a line break in cells, blank rows, a column the run does not read').table!
    expect(edge.columns.color).toBeUndefined()
    const colored = withCell(edge, 0, 'color', 'BLU')
    expect(colored.header.at(-1)).toBe('Color')
    expect(cellOf(colored, 0, 'color')).toBe('BLU')
    // An empty cell typed where there is no column leaves the list as it was.
    expect(withCell(edge, 0, 'level', '')).toBe(edge)
    // A row holding cells past the header keeps them: the new column goes past the widest row.
    const unnamed: WireTable = { header: ['From device', 'To device', 'Gauge', 'Qty', 'Route inside'], columns: { from_device: 0, to_device: 1, gauge: 2, qty: 3, route_inside: 4 }, rows: [['TB1', 'K1', '14', '2', '4', 'BLU'], ['TB2', 'K2', '18', '1', '3']] }
    const added = withCell(unnamed, 1, 'color', 'RED')
    expect(added.header).toEqual([...unnamed.header, '', 'Color'])
    expect(added.rows[0]).toEqual(unnamed.rows[0])
    expect(cellOf(added, 1, 'color')).toBe('RED')
  })

  it('places a copied block from the focused cell across the columns shown, adding rows', () => {
    const block = 'TB9\tK9\t16\nTB10\tK10\t\r\n'
    expect(splitBlock(block)).toEqual([['TB9', 'K9', '16'], ['TB10', 'K10', '']])
    const t = pasteBlock(blankTable(1), 0, [...REQUIRED], 'from_device', block)
    expect([0, 1].map(r => REQUIRED.map(k => cellOf(t, r, k)))).toEqual([['TB9', 'K9', '16', '', ''], ['TB10', 'K10', '', '', '']])
    // From the Qty column, the third cell has no column left to go to and is left out.
    const late = pasteBlock(blankTable(1), 0, [...REQUIRED], 'qty', '2\t3.5\t9')
    expect(['qty', 'route_inside'].map(k => cellOf(late, 0, k as ColumnKey))).toEqual(['2', '3.5'])
    expect(late.rows[0]).toHaveLength(COLUMN_KEYS.indexOf('route_inside') + 1)
  })

  it('removes a row, and an empty grid holds no list', () => {
    const t = removeRow(sample, 0)
    expect(t.rows).toEqual(sample.rows.slice(1))
    expect(hasRows(blankTable())).toBe(false)
    expect(hasRows(t)).toBe(true)
  })
})

describe('a paste', () => {
  it('is a whole list when its first line is a header, else a block of cells', () => {
    expect(isWholeList(sampleList)).toBe(true)
    expect(isWholeList('From device\tTo device\tGauge\nA\tB\t18')).toBe(true)
    expect(isWholeList('\uFEFFFrom,To,AWG,Qty,Inside\nA,B,18,1,2')).toBe(true)
    expect(isWholeList('TB1\tK1\t18\t1\t2')).toBe(false)
    expect(isWholeList('Gauge')).toBe(false)
    // A CSV header that quotes its names.
    expect(isWholeList('"From device","To device","Gauge","Qty","Route inside"\nTB1,K1,14,2,4')).toBe(true)
    // A list headed in the Spanish page's own column names (the audit of Jan 1, 2027) is a whole list too.
    expect(isWholeList('Dispositivo de origen\tDispositivo de destino\tCalibre\tCantidad\tRuta dentro\nTB1\tK1\t14\t2\t4')).toBe(true)
  })
})

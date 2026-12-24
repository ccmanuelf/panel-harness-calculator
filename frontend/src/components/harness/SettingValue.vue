<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { language } from '@/i18n'
import { keyWord, valueWord } from '@/lib/settingValueWords'
import { plain } from '@/lib/units'

// A setting's value as people read it: a number with no float tail, a pick or a table as labeled lines, never JSON.
// Rows of a table read "name: value · name: value", one row a line. On the Spanish page the shipped keys and names
// inside read in Spanish (lib/settingValueWords.ts).
const props = defineProps<{ value: unknown, depth?: number }>()
const { t } = useI18n()
const depth = computed(() => props.depth ?? 0)

// `under` is the field a value sits in, so a catalog's part or item name stays as written.
function scalar(v: unknown, under?: string): string {
  if (v === null || v === undefined || v === '')
    return t('settings.notSet')
  if (typeof v === 'number')
    return plain(v, language.value, 6)
  if (typeof v === 'boolean')
    return v ? t('settings.yes') : t('settings.no')
  return valueWord(String(v), language.value, under)
}
const key = (k: string) => keyWord(k, language.value)
const isScalar = (v: unknown) => v === null || typeof v !== 'object'
function inline(v: Record<string, unknown>): string {
  return Object.entries(v).map(([k, x]) => `${key(k)}: ${isScalar(x) ? scalar(x, k) : Array.isArray(x) ? x.map(y => isScalar(y) ? scalar(y, k) : '…').join(', ') : Object.entries(x as object).map(([a, b]) => `${key(a)} ${isScalar(b) ? scalar(b, a) : '…'}`).join(', ')}`).join(' · ')
}
</script>

<template>
  <span v-if="isScalar(value)" class="sv num">{{ scalar(value) }}</span>
  <ol v-else-if="Array.isArray(value)" class="sv-list">
    <li v-for="(row, i) in value" :key="i">
      {{ isScalar(row) ? scalar(row) : inline(row as Record<string, unknown>) }}
    </li>
  </ol>
  <dl v-else class="sv-map">
    <template v-for="(v, k) in (value as Record<string, unknown>)" :key="k">
      <dt>{{ key(String(k)) }}</dt>
      <dd>
        <SettingValue v-if="depth < 3 && !isScalar(v)" :value="v" :depth="depth + 1" />
        <template v-else>{{ isScalar(v) ? scalar(v, String(k)) : '…' }}</template>
      </dd>
    </template>
  </dl>
</template>

<style scoped>
.sv-list { margin: 0; padding-left: 20px; font-size: 14px; }
.sv-list li { margin: 2px 0; overflow-wrap: anywhere; }
.sv-map { display: grid; grid-template-columns: minmax(0, max-content) minmax(0, 1fr); gap: 2px 14px; margin: 0; font-size: 14px; }
.sv-map dt { color: var(--muted-foreground); overflow-wrap: anywhere; }
.sv-map dd { margin: 0; overflow-wrap: anywhere; }
/* On a phone a long name beside its value left the value a letter wide; each name sits above its value instead. */
@container (max-width: 700px) {
  .sv-map { grid-template-columns: minmax(0, 1fr); gap: 0; }
  .sv-map dd { padding-left: 12px; margin-bottom: 6px; }
}
</style>

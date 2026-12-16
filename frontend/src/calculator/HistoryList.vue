<script setup lang="ts">
import type { ColDef } from 'ag-grid-community'
import type { SavedSummary } from './types'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import DataGrid from '@/components/shared/DataGrid.vue'
import { numberColumn } from '@/design-system/grid-theme.js'
import { when } from './format'

const props = defineProps<{ results: SavedSummary[] }>()
const emit = defineEmits<{ open: [id: number] }>()
const { t } = useI18n()

const rows = computed(() => props.results.map(r => ({ ...r, when: when(r.created_at) })))
const showsCost = computed(() => props.results.some(r => r.total_cost !== undefined))
const columns = computed<ColDef[]>(() => [
  { field: 'id', headerName: t('history.columns.id'), ...numberColumn(0) },
  { field: 'name', headerName: t('history.columns.name'), flex: 1, minWidth: 160 },
  { field: 'when', headerName: t('history.columns.when') },
  { field: 'created_by', headerName: t('history.columns.who') },
  { field: 'product_type', headerName: t('history.columns.product') },
  { field: 'total_hours', headerName: t('history.columns.hours'), ...numberColumn(4) },
  { field: 'limit_area', headerName: t('history.columns.limit') },
  ...(showsCost.value ? [{ field: 'total_cost', headerName: t('history.columns.cost'), ...numberColumn(2) }] : []),
])
</script>

<template>
  <p v-if="!results.length" class="text-body text-muted-foreground">
    {{ t('history.empty') }}
  </p>
  <DataGrid v-else :rows="rows" :columns="columns" data-testid="history" @select="$event !== null && emit('open', Number($event))" />
</template>

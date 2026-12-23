<script setup lang="ts">
import type { Lang, SavedSummary, SavedView } from '@/api'
import { IconHistory } from '@tabler/icons-vue'
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import CalcLayout from '@/components/calc/CalcLayout.vue'
import AreasPanel from '@/components/harness/AreasPanel.vue'
import ExportsPanel from '@/components/harness/ExportsPanel.vue'
import HarnessAnswer from '@/components/harness/HarnessAnswer.vue'
import ResultDetails from '@/components/harness/ResultDetails.vue'
import { api } from '@/api'
import { units } from '@/composables/useUnits'
import { language } from '@/i18n'
import { areaName } from '@/lib/names'
import { runName } from '@/lib/settingWords'
import { shown } from '@/lib/units'
import { words } from '@/lib/words'

// Saved results: the list, and one result opened as the Run screen shows it, read again in the reader's language and
// units. A saved result is never changed.
const props = defineProps<{ productTypes?: Record<string, string> }>()
const { t } = useI18n()
const list = ref<SavedSummary[]>([])
const open = ref<SavedView | null>(null)
const SOLO_USER = 'Solo user'

// Solo mode has no accounts: a run was made by whoever uses this computer, so the page says that instead of a name.
const by = (name: string) => (name === SOLO_USER ? t('saved.solo') : name)
const when = (iso: string | null) => (iso ? new Date(iso).toLocaleString(language.value === 'es' ? 'es-MX' : 'en-US', { dateStyle: 'medium', timeStyle: 'short' }) : '')
const meta = computed(() => open.value
  ? t('result.meta', { id: open.value.id, name: runName(open.value.name), version: open.value.settings_version, by: by(open.value.created_by), at: when(open.value.created_at) })
  : '')

async function refresh() {
  list.value = await api.results().catch(() => [])
}

async function show(id: number) {
  open.value = await api.result(id, language.value as Lang, units.value)
}

watch([language, units], () => {
  if (open.value?.id)
    show(open.value.id)
})

onMounted(refresh)
defineExpose({ refresh })
</script>

<template>
  <div class="@container">
    <div class="shell-wrap pt-5">
      <section class="panel" aria-labelledby="saved-heading">
        <h2 id="saved-heading" class="hic"><IconHistory class="ic" aria-hidden="true" />{{ t('saved.title') }}</h2>
        <p v-if="!list.length" class="muted">{{ t('saved.none') }}</p>
        <div v-else class="scroll">
          <table data-testid="saved-list">
            <thead>
              <tr>
                <th class="r">#</th>
                <th>{{ t('saved.name') }}</th>
                <th class="wide">{{ t('saved.product') }}</th>
                <th>{{ t('saved.limit') }}</th>
                <th class="r wide">{{ t('saved.hours') }}</th>
                <th class="wide">{{ t('saved.by') }}</th>
                <th class="wide">{{ t('saved.at') }}</th>
                <th />
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in list" :key="row.id" :class="{ picked: open?.id === row.id }" :data-result="row.id">
                <td class="r">{{ row.id }}</td>
                <td>{{ runName(row.name) }}</td>
                <td class="wide">{{ row.product_type ? (props.productTypes?.[row.product_type] ?? words(row.product_type)) : '' }}</td>
                <td>{{ row.limit_area ? areaName(row.limit_area, language) : '' }}</td>
                <td class="r num wide">{{ shown(row.total_hours, 4, language) }}</td>
                <td class="wide">{{ by(row.created_by) }}</td>
                <td class="wide">{{ when(row.created_at) }}</td>
                <td>
                  <button type="button" class="obtn" :aria-label="t('saved.openOne', { id: row.id })" @click="show(row.id)">
                    {{ t('saved.open') }}
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>
    <CalcLayout v-if="open" data-testid="saved-result">
      <template #answer>
        <HarnessAnswer :view="open" empty="" math-id="saved-math">
          <p class="meta" data-testid="saved-meta">{{ meta }}</p>
        </HarnessAnswer>
        <ExportsPanel v-if="open.id !== null" :id="open.id" />
      </template>
      <template #side>
        <AreasPanel :view="open" />
      </template>
      <div class="shell-wrap">
        <!-- Keyed by the result, so each saved result opens with its detail folded. -->
        <ResultDetails :key="open.id ?? ''" :view="open" math-id="saved-math" :product-types="productTypes" />
      </div>
    </CalcLayout>
  </div>
</template>

<style scoped>
.panel { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 20px; }
.hic { display: flex; align-items: center; gap: 8px; font-size: 17px; font-weight: 700; margin-bottom: 10px; }
.hic :deep(svg) { color: var(--subtle-foreground); }
.muted { color: var(--muted-foreground); font-size: 14px; margin: 0; }
.meta { font-size: 14px; color: var(--muted-foreground); margin: 0; }
.scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th { text-align: left; font-weight: 600; color: var(--muted-foreground); padding: 6px 10px; border-bottom: 1px solid var(--border-strong); }
td { padding: 4px 10px; border-bottom: 1px solid var(--border); }
tr.picked td { background: var(--secondary); }
.r { text-align: right; }
/* On a phone the list keeps the number, the name, the limiting area and Open in view; the rest shows once opened. */
@container (max-width: 700px) { .panel { padding: 14px; border-radius: var(--radius); } .wide { display: none; } }
</style>

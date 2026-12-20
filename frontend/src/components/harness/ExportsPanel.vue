<script setup lang="ts">
import type { ExportKind, Lang } from '@/api'
import { IconDownload } from '@tabler/icons-vue'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { api, ApiError } from '@/api'
import { units } from '@/composables/useUnits'
import { language } from '@/i18n'

// The exports of a saved result, placed right under the answer card, where the guide line says they are. Each is
// fetched with the sign-in header and saved under the name the server gives.
const props = defineProps<{ id: number }>()
const { t } = useI18n()
const kinds: ExportKind[] = ['pdf', 'xlsx', 'csv', 'json']
const timeZone = Intl.DateTimeFormat().resolvedOptions().timeZone
const busy = ref<ExportKind | null>(null)

async function get(kind: ExportKind) {
  busy.value = kind
  try {
    await api.download(api.exportPath(props.id, kind, units.value, language.value as Lang, timeZone))
  }
  catch (error) {
    toast.error(t('result.exportFailed', { message: error instanceof ApiError ? error.problems.join(' ') : String(error) }))
  }
  finally {
    busy.value = null
  }
}
</script>

<template>
  <section class="panel" aria-labelledby="exports-heading" data-testid="exports">
    <div class="ph">
      <h3 id="exports-heading" class="hic"><IconDownload class="ic" aria-hidden="true" />{{ t('result.exportTitle', { id }) }}</h3>
      <span class="muted">{{ t('result.exportLead') }}</span>
    </div>
    <div class="links">
      <button v-for="kind in kinds" :key="kind" type="button" class="obtn" :data-format="kind" :disabled="busy !== null" @click="get(kind)">
        {{ t(`result.export.${kind}`) }}
      </button>
    </div>
  </section>
</template>

<style scoped>
.panel { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 16px 20px; margin-top: 12px; min-width: 0; }
.ph { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
.ph h3 { font-size: 17px; font-weight: 700; }
.hic { display: inline-flex; align-items: center; gap: 8px; }
.hic :deep(svg) { color: var(--subtle-foreground); }
.muted { color: var(--muted-foreground); font-size: 14px; }
.links { display: flex; flex-wrap: wrap; gap: 8px; }
@container (max-width: 700px) { .panel { padding: 14px; border-radius: var(--radius); } }
</style>

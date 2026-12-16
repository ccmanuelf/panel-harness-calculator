<script setup lang="ts">
import type { SettingsAnswer } from './types'
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import Field from '@/components/shared/Field.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { call } from './api'
import { compact, when } from './format'
import NativeSelect from './NativeSelect.vue'

const props = defineProps<{ settings: SettingsAnswer }>()
const emit = defineEmits<{ changed: [] }>()
const { t } = useI18n()

const editing = ref<string | null>(null)
const draft = ref({ text: '', source: 'entered', note: '', why: '' })
const versions = ref<{ id: number, created_at: string, created_by: string, note: string }[]>([])

onMounted(async () => {
  versions.value = await call<typeof versions.value>('GET', '/settings/versions').catch(() => [])
})

function edit(key: string) {
  const s = props.settings.settings[key]!
  editing.value = key
  draft.value = { text: JSON.stringify(s.value, null, 2), source: 'entered', note: s.note ?? '', why: '' }
}

async function save(key: string) {
  let value: unknown
  try {
    value = JSON.parse(draft.value.text)
  }
  catch {
    toast.error(t('settings.badJson'))
    return
  }
  try {
    const answer = await call<{ version: number }>('PUT', '/settings', {
      changes: { [key]: { value, source: draft.value.source, note: draft.value.note } },
      note: draft.value.why,
    })
    toast.success(t('settings.saved', { id: answer.version }))
    editing.value = null
    emit('changed')
    versions.value = await call<typeof versions.value>('GET', '/settings/versions').catch(() => [])
  }
  catch (error) {
    toast.error((error as Error).message)
  }
}
</script>

<template>
  <div class="flex flex-col gap-3">
    <p class="text-body" data-testid="settings-version">
      {{ t('settings.version', { id: settings.version.id, when: when(settings.version.created_at), who: settings.version.created_by, note: settings.version.note }) }}
    </p>
    <p v-if="!settings.editable" class="text-body text-muted-foreground">
      {{ t('settings.readOnly') }}
    </p>
    <Card v-for="(s, key) in settings.settings" :key="key" :data-testid="`setting-${key}`">
      <CardContent class="flex flex-col gap-2">
        <div class="flex flex-wrap items-center gap-2">
          <span class="font-medium">{{ s.name }}</span>
          <span class="text-label text-muted-foreground">{{ s.unit }}</span>
          <StatusChip tone="neutral" :label="s.source" />
          <StatusChip v-if="s.estimate" tone="warning" :label="t('settings.estimate')" />
          <Button v-if="settings.editable && editing !== key" class="ml-auto" size="sm" @click="edit(String(key))">
            {{ t('settings.edit') }}
          </Button>
        </div>
        <template v-if="editing === key">
          <Field v-slot="{ id }" :label="t('settings.value')">
            <textarea
              :id="id"
              v-model="draft.text"
              rows="6"
              class="w-full rounded-md border border-input bg-card px-2.5 py-1 font-mono text-label outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
            />
          </Field>
          <div class="grid gap-2 sm:grid-cols-3">
            <Field v-slot="{ id }" :label="t('settings.source')">
              <NativeSelect :id="id" v-model="draft.source" :options="settings.source_tags.map(tag => ({ value: tag, label: tag }))" />
            </Field>
            <Field v-slot="{ id }" :label="t('settings.note')">
              <Input :id="id" v-model="draft.note" />
            </Field>
            <Field v-slot="{ id }" :label="t('settings.changeNote')">
              <Input :id="id" v-model="draft.why" />
            </Field>
          </div>
          <div class="flex gap-2">
            <Button variant="primary" size="sm" @click="save(String(key))">
              {{ t('settings.save') }}
            </Button>
            <Button size="sm" @click="editing = null">
              {{ t('settings.cancel') }}
            </Button>
          </div>
        </template>
        <template v-else>
          <code class="break-all text-label">{{ compact(s.value) }}</code>
          <p v-if="s.note" class="text-label text-muted-foreground">
            {{ s.note }}
          </p>
        </template>
      </CardContent>
    </Card>
    <h3 class="text-heading-compact">
      {{ t('settings.versions') }}
    </h3>
    <ul class="flex flex-col gap-1 text-body">
      <li v-for="v in versions" :key="v.id">
        {{ t('settings.version', { id: v.id, when: when(v.created_at), who: v.created_by, note: v.note }) }}
      </li>
    </ul>
  </div>
</template>

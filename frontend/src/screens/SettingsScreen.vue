<script setup lang="ts">
import type { SettingsAnswer, SettingsVersion } from '@/api'
import { IconHistory, IconPencil, IconSettings } from '@tabler/icons-vue'
import { onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import SettingValue from '@/components/harness/SettingValue.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import { api, ApiError } from '@/api'
import { language } from '@/i18n'
import { isDemo } from '@/session'
import { personName, settingName, settingNote, settingNoteShown, settingUnit, versionNote } from '@/lib/settingWords'

// Every setting by its plain name (in the page's language, lib/settingWords.ts), with its unit, where its value came from and whether it is an estimate. Readers
// and Creators read them (rates and prices are left out by the server); a PowerUser or Admin edits one at a time,
// and each save makes a new settings version with a note.
const props = defineProps<{ answer: SettingsAnswer }>()
const emit = defineEmits<{ saved: [] }>()
const { t, te } = useI18n()

const editing = ref<string | null>(null)
const draft = ref({ text: '', note: '', why: '' })
const versions = ref<SettingsVersion[]>([])
const saving = ref(false)

const when = (iso: string) => new Date(iso).toLocaleString(language.value === 'es' ? 'es-MX' : 'en-US', { dateStyle: 'medium', timeStyle: 'short' })
const sourceWord = (tag: string) => (te(`source.${tag.replace(/ /g, '_')}`) ? t(`source.${tag.replace(/ /g, '_')}`) : tag)

async function loadVersions() {
  versions.value = await api.versions().catch(() => [])
}
onMounted(loadVersions)
watch(() => props.answer.version.id, loadVersions)

// The note box shows the note as the page reads it: a shipped note in the page's language. Left as shown, in either
// language (the switch may change between opening the box and saving it), the save sends the note as stored, so a
// Spanish save does not turn a shipped English note into a note of its own.
function edit(key: string) {
  const s = props.answer.settings[key]!
  editing.value = key
  draft.value = { text: JSON.stringify(s.value, null, 2), note: settingNote(key, s), why: '' }
}
const noteToSave = (key: string) => {
  const s = props.answer.settings[key]!
  return settingNoteShown(key, s).includes(draft.value.note) ? s.note ?? '' : draft.value.note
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
  saving.value = true
  try {
    const answer = await api.saveSettings({ [key]: { value, note: noteToSave(key) } }, draft.value.why, language.value)
    toast.success(t('settings.saved', { id: answer.version }))
    editing.value = null
    emit('saved')
  }
  catch (error) {
    toast.error(error instanceof ApiError ? error.problems.join(' ') : String(error))
  }
  finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="stack" data-testid="settings">
    <section class="panel" aria-labelledby="settings-heading">
      <h2 id="settings-heading" class="hic"><IconSettings class="ic" aria-hidden="true" />{{ t('settings.title') }}</h2>
      <p data-testid="settings-version">
        {{ t('settings.version', { id: answer.version.id, when: when(answer.version.created_at), who: personName(answer.version.created_by) }) }}
      </p>
      <p class="muted" data-testid="settings-editable">{{ isDemo ? t('settings.demo') : answer.editable ? t('settings.editable') : t('settings.readOnly') }}</p>
    </section>

    <section v-for="(s, key) in answer.settings" :key="key" class="panel" :data-testid="`setting-${key}`">
      <div class="sh">
        <h3 class="sname">{{ settingName(String(key), s) }}</h3>
        <span v-if="s.unit" class="muted">{{ settingUnit(String(key), s) }}</span>
        <StatusChip tone="neutral" :label="sourceWord(s.source)" />
        <StatusChip v-if="s.estimate" tone="warning" :label="t('settings.estimate')" />
        <button v-if="answer.editable && editing !== key" type="button" class="obtn ml-auto" :aria-label="t('settings.editOne', { name: settingName(String(key), s) })" @click="edit(String(key))">
          <IconPencil class="ic" aria-hidden="true" />{{ t('settings.edit') }}
        </button>
      </div>
      <template v-if="editing === key">
        <label class="lab" :for="`value-${key}`">{{ t('settings.value') }}</label>
        <textarea :id="`value-${key}`" v-model="draft.text" rows="8" class="ta" />
        <div class="row">
          <div class="f">
            <label :for="`note-${key}`">{{ t('settings.note') }}</label>
            <input :id="`note-${key}`" v-model="draft.note">
          </div>
          <div class="f">
            <label :for="`why-${key}`">{{ t('settings.changeNote') }}</label>
            <input :id="`why-${key}`" v-model="draft.why">
          </div>
        </div>
        <div class="acts">
          <button type="button" class="obtn primary" :disabled="saving" @click="save(String(key))">{{ t('settings.save') }}</button>
          <button type="button" class="obtn" @click="editing = null">{{ t('settings.cancel') }}</button>
        </div>
      </template>
      <template v-else>
        <SettingValue :value="s.value" />
        <p v-if="s.note" class="muted">{{ settingNote(String(key), s) }}</p>
      </template>
    </section>

    <section class="panel" aria-labelledby="versions-heading">
      <h2 id="versions-heading" class="hic"><IconHistory class="ic" aria-hidden="true" />{{ t('settings.versions') }}</h2>
      <ul class="vl">
        <li v-for="v in versions" :key="v.id">
          {{ t('settings.version', { id: v.id, when: when(v.created_at), who: personName(v.created_by) }) }}<template v-if="v.note"> · {{ versionNote(v.note) }}</template>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 12px; padding-bottom: 28px; }
.panel { display: flex; flex-direction: column; gap: 8px; background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 16px 20px; min-width: 0; }
.hic { display: flex; align-items: center; gap: 8px; font-size: 17px; font-weight: 700; }
.hic :deep(svg) { color: var(--subtle-foreground); }
.sh { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.sname { font-size: 16px; font-weight: 700; }
.muted { color: var(--muted-foreground); font-size: 14px; margin: 0; }
.lab, .f label { font-size: 14px; font-weight: 500; color: var(--muted-foreground); }
.ta { width: 100%; border: 1px solid var(--input); border-radius: 9px; background: var(--card); padding: 8px 10px; font: 14px/1.4 ui-monospace, SFMono-Regular, Menlo, monospace; color: var(--foreground); }
.row { display: grid; grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr)); gap: 10px; }
.f { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.f input { height: 42px; border: 1px solid var(--input); border-radius: 9px; background: var(--card); padding: 0 10px; font-size: 16px; color: var(--foreground); min-width: 0; }
.acts { display: flex; flex-wrap: wrap; gap: 8px; }
.vl { margin: 0; padding-left: 20px; font-size: 14px; }
@container (max-width: 700px) { .panel { padding: 14px; border-radius: var(--radius); } .f input { height: 44px; } }
</style>

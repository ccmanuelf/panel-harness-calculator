<script setup lang="ts">
import type { SavedSummary, SavedView, SettingsAnswer } from './types'
import { onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import AccountsView from './AccountsView.vue'
import { call } from './api'
import GuideView from './GuideView.vue'
import HistoryList from './HistoryList.vue'
import ResultView from './ResultView.vue'
import RunForm from './RunForm.vue'
import { canRun, isAdmin, me, refreshMe, signOut } from './session'
import SettingsView from './SettingsView.vue'
import SignInCard from './SignInCard.vue'

const { t } = useI18n()
const tab = ref('run')
const settings = ref<SettingsAnswer | null>(null)
const results = ref<SavedSummary[]>([])
const view = ref<SavedView | null>(null)
const loadFailed = ref(false)

async function load() {
  try {
    settings.value = await call<SettingsAnswer>('GET', '/settings')
    results.value = await call<SavedSummary[]>('GET', '/results')
  }
  catch (error) {
    toast.error((error as Error).message)
  }
}

onMounted(async () => {
  try {
    await refreshMe()
  }
  catch {
    loadFailed.value = true
  }
})

// Load what this person may see whenever who is asking changes: a sign-in, a sign-out, a mode switch.
watch(() => [me.value?.signed_in, me.value?.role, me.value?.name], async ([signedIn]) => {
  settings.value = null
  view.value = null
  if (!signedIn)
    return
  tab.value = canRun.value ? 'run' : 'history'
  await load()
})

async function onSaved(saved: SavedView) {
  view.value = saved
  results.value = await call<SavedSummary[]>('GET', '/results').catch(() => results.value)
}

async function open(id: number) {
  try {
    view.value = await call<SavedView>('GET', `/results/${id}`)
    tab.value = 'history'
  }
  catch (error) {
    toast.error((error as Error).message)
  }
}
</script>

<template>
  <p v-if="loadFailed" class="text-body text-muted-foreground">
    {{ t('shell.apiUnreachable') }}
  </p>
  <SignInCard v-else-if="me && !me.signed_in" />
  <div v-else-if="me && settings" class="flex flex-col gap-4">
    <div class="flex items-center gap-2 text-label text-muted-foreground" data-testid="who">
      <span>{{ me.mode === 'solo' ? t('session.solo') : t('session.signedIn', { name: me.name, role: me.role }) }}</span>
      <Button v-if="me.mode === 'team'" variant="ghost" size="sm" @click="signOut">
        {{ t('session.signOut') }}
      </Button>
    </div>
    <!-- Hidden tabs stay mounted, so typed input survives a look at another tab; one result view shows at a time. -->
    <Tabs v-model="tab" :unmount-on-hide="false" class="flex flex-col gap-4">
      <!-- At phone width the five labels are wider than the screen, so they wrap onto a second row. -->
      <TabsList class="max-w-full flex-wrap justify-start group-data-horizontal/tabs:h-auto">
        <TabsTrigger v-if="canRun" value="run">
          {{ t('tabs.run') }}
        </TabsTrigger>
        <TabsTrigger value="history">
          {{ t('tabs.history') }}
        </TabsTrigger>
        <TabsTrigger value="settings">
          {{ t('tabs.settings') }}
        </TabsTrigger>
        <TabsTrigger v-if="isAdmin" value="accounts">
          {{ t('tabs.accounts') }}
        </TabsTrigger>
        <TabsTrigger value="guide">
          {{ t('tabs.guide') }}
        </TabsTrigger>
      </TabsList>

      <TabsContent v-if="canRun" value="run" class="flex flex-col gap-4">
        <RunForm :settings="settings" @saved="onSaved" />
        <ResultView v-if="view && tab === 'run'" :key="view.id" :view="view" />
      </TabsContent>
      <TabsContent value="history" class="flex flex-col gap-4">
        <HistoryList :results="results" @open="open" />
        <ResultView v-if="view && tab === 'history'" :key="view.id" :view="view" />
      </TabsContent>
      <TabsContent value="settings">
        <SettingsView :settings="settings" @changed="load" />
      </TabsContent>
      <TabsContent v-if="isAdmin" value="accounts">
        <AccountsView />
      </TabsContent>
      <TabsContent value="guide">
        <GuideView />
      </TabsContent>
    </Tabs>
  </div>
</template>

<script setup lang="ts">
import type { RunInputs, SettingsAnswer } from '@/api'
import { IconRuler2 } from '@tabler/icons-vue'
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { productNames } from '@/lib/names'
import AppShell from '@/components/shared/AppShell.vue'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { api } from '@/api'
import { units } from '@/composables/useUnits'
import AccountsScreen from '@/screens/AccountsScreen.vue'
import GuideScreen from '@/screens/GuideScreen.vue'
import RunScreen from '@/screens/RunScreen.vue'
import SavedScreen from '@/screens/SavedScreen.vue'
import SettingsScreen from '@/screens/SettingsScreen.vue'
import SimpleScreen from '@/screens/SimpleScreen.vue'
import SignIn from '@/screens/SignIn.vue'
import { canRun, isAdmin, isConfigurator, isDemo, me, refreshMe } from '@/session'

const { t, locale } = useI18n()
const settings = ref<SettingsAnswer | null>(null)
const failed = ref(false)
const tab = ref('')
const savedScreen = ref<InstanceType<typeof SavedScreen> | null>(null)
const runScreen = ref<InstanceType<typeof RunScreen> | null>(null)
const metric = computed(() => units.value === 'metric')
const signedIn = computed(() => me.value?.signed_in === true)

async function loadSettings() {
  settings.value = await api.settings()
}

onMounted(async () => {
  try {
    await refreshMe()
  }
  catch {
    failed.value = true
  }
})

// Load what this person may see whenever who is asking changes: a sign-in, a sign-out, a mode switch.
watch(() => [me.value?.signed_in, me.value?.role, me.value?.name], async () => {
  settings.value = null
  if (!signedIn.value)
    return
  try {
    await loadSettings()
    // The simple first screen opens first, for every role (the owner, Dec 23); the full planner is one tab away.
    tab.value = 'simple'
  }
  catch {
    failed.value = true
  }
})

// "Open the full planner" on the simple first screen: the planner, filled with that order.
async function openPlanner(inputs: RunInputs, sample: boolean, people: string) {
  runScreen.value?.fill(inputs, sample, people)
  tab.value = 'run'
  await nextTick()
  window.scrollTo({ top: 0 })
}

async function signOut() {
  await api.signOut()
  await refreshMe()
}

const who = computed(() => {
  if (!me.value)
    return ''
  if (isDemo.value)
    return t('app.signedInAs', { user: t('app.visitor'), role: t(`calc.role.${(me.value.role ?? 'Reader').toLowerCase()}`) })
  if (me.value.mode === 'solo')
    return t('app.solo')
  return t('app.signedInAs', { user: me.value.name, role: t(`calc.role.${(me.value.role ?? 'Reader').toLowerCase()}`) })
})
</script>

<template>
  <AppShell :subtitle="t('app.subtitle')">
    <template #controls>
      <!-- At the narrowest phone widths the app bar has no room for one more switch, so it moves to the tab row. -->
      <div class="seg @max-[361px]:hidden" role="group" :aria-label="t('shell.units')" data-testid="units">
        <button type="button" :aria-pressed="!metric" :aria-label="t('shell.us')" @click="units = 'us'">
          <IconRuler2 class="ic @max-[700px]:hidden" aria-hidden="true" /><span>ft</span>
        </button>
        <button type="button" :aria-pressed="metric" :aria-label="t('shell.metric')" @click="units = 'metric'">
          <span>m</span>
        </button>
      </div>
    </template>

    <p v-if="failed" role="alert" class="shell-wrap pt-5 text-destructive">
      {{ t('app.loadFailed') }}
    </p>
    <div v-else-if="me && !signedIn" class="shell-wrap pt-5">
      <SignIn />
    </div>
    <Tabs v-else-if="me && settings" v-model="tab" :unmount-on-hide="false">
      <!-- The public demo's line, above every screen (the owner's words, Dec 23). -->
      <p v-if="isDemo" class="shell-wrap demo" role="note" data-testid="demo-line">{{ t('app.demo') }}</p>
      <!-- Its short second line, under it (the owner's "Add a short second line", Dec 25). -->
      <p v-if="isDemo" class="shell-wrap demo-second" role="note" data-testid="demo-line-2">{{ t('app.demoServer') }}</p>
      <div class="shell-wrap tabbar">
        <TabsList class="max-w-full flex-wrap justify-start group-data-horizontal/tabs:h-auto">
          <TabsTrigger class="@max-[700px]:min-h-11" value="simple">{{ t('tabs.simple') }}</TabsTrigger>
          <TabsTrigger class="@max-[700px]:min-h-11" v-if="canRun" value="run">{{ t('tabs.run') }}</TabsTrigger>
          <TabsTrigger class="@max-[700px]:min-h-11" value="saved">{{ t('tabs.saved') }}</TabsTrigger>
          <TabsTrigger class="@max-[700px]:min-h-11" value="settings">{{ t('tabs.settings') }}</TabsTrigger>
          <TabsTrigger class="@max-[700px]:min-h-11" v-if="isAdmin && !isDemo" value="accounts">{{ t('tabs.accounts') }}</TabsTrigger>
          <TabsTrigger class="@max-[700px]:min-h-11" value="guide">{{ t('tabs.guide') }}</TabsTrigger>
        </TabsList>
        <div class="seg @min-[361px]:hidden" role="group" :aria-label="t('shell.units')" data-testid="units-narrow">
          <button type="button" :aria-pressed="!metric" :aria-label="t('shell.us')" @click="units = 'us'">ft</button>
          <button type="button" :aria-pressed="metric" :aria-label="t('shell.metric')" @click="units = 'metric'">m</button>
        </div>
        <span class="who" data-testid="who">{{ who }}</span>
        <button v-if="me.mode === 'team'" type="button" class="obtn" data-testid="sign-out" @click="signOut">{{ t('app.signOut') }}</button>
      </div>
      <TabsContent value="simple">
        <!-- Kept alive but out of the page while another tab shows, so the planner's fields and answer are the only ones
             there, and the simple screen's order is still there on the way back. -->
        <KeepAlive>
          <SimpleScreen
            v-if="tab === 'simple'"
            :settings="settings"
            :can-run="canRun"
            :configurator="isConfigurator"
            @open-planner="openPlanner"
            @open-saved="tab = 'saved'"
          />
        </KeepAlive>
      </TabsContent>
      <TabsContent v-if="canRun" value="run">
        <RunScreen ref="runScreen" :settings="settings" :configurator="isConfigurator" @saved="savedScreen?.refresh()" @settings-changed="loadSettings" />
      </TabsContent>
      <TabsContent value="saved">
        <SavedScreen ref="savedScreen" :product-types="productNames(settings.settings.product_types?.value, locale)" />
      </TabsContent>
      <TabsContent value="settings">
        <div class="shell-wrap pt-5"><SettingsScreen :answer="settings" @saved="loadSettings" /></div>
      </TabsContent>
      <TabsContent v-if="isAdmin && !isDemo" value="accounts">
        <div class="shell-wrap pt-5"><AccountsScreen /></div>
      </TabsContent>
      <TabsContent value="guide">
        <div class="shell-wrap pt-5"><GuideScreen :role="me.role ?? null" /></div>
      </TabsContent>
    </Tabs>
    <template #footer>
      {{ t('app.footer') }}
    </template>
  </AppShell>
</template>

<style scoped>
.tabbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; padding-top: 14px; }
.demo { padding-top: 12px; font-size: 14px; font-weight: 600; }
.demo-second { padding-top: 2px; font-size: 14px; color: var(--muted-foreground); }
.who { margin-left: auto; font-size: 14px; color: var(--muted-foreground); }
</style>

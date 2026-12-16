<script setup lang="ts">
import type { Account, Role } from './types'
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import Field from '@/components/shared/Field.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { call, saveToken } from './api'
import NativeSelect from './NativeSelect.vue'
import { me, refreshMe } from './session'

const { t } = useI18n()
const ROLES: Role[] = ['Reader', 'Creator', 'PowerUser', 'Admin']
const roleOptions = ROLES.map(value => ({ value, label: value }))

const accounts = ref<Account[]>([])
const first = ref({ username: '', password: '' })
const added = ref({ username: '', password: '', role: 'Creator' })
// A new password an Admin types for one account, by account id; cleared once saved.
const newPassword = ref<Record<number, string>>({})

async function load() {
  accounts.value = await call<Account[]>('GET', '/users').catch(() => [])
}
onMounted(load)

async function switchMode(mode: 'solo' | 'team') {
  try {
    const answer = await call<{ token: string | null }>('POST', '/mode', mode === 'team' ? { mode, ...first.value } : { mode })
    saveToken(answer.token)
    first.value = { username: '', password: '' }
    toast.success(t('accounts.switched'))
    await refreshMe()
    await load()
  }
  catch (error) {
    toast.error((error as Error).message)
  }
}

async function add() {
  try {
    const account = await call<Account>('POST', '/users', added.value)
    toast.success(t('accounts.added', { name: account.username }))
    added.value = { username: '', password: '', role: 'Creator' }
    await load()
  }
  catch (error) {
    toast.error((error as Error).message)
  }
}

async function change(account: Account, body: Partial<Account> & { password?: string }) {
  try {
    await call('PATCH', `/users/${account.id}`, body)
    if (body.password)
      newPassword.value[account.id] = ''
    toast.success(t('accounts.changed', { name: account.username }))
  }
  catch (error) {
    toast.error((error as Error).message)
  }
  await load()
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <Card>
      <CardContent class="flex flex-col gap-2">
        <h2 class="text-heading-compact">
          {{ t('accounts.mode') }}
        </h2>
        <p class="text-body" data-testid="mode">
          {{ me?.mode === 'team' ? t('accounts.team') : t('accounts.solo') }}
        </p>
        <template v-if="me?.mode === 'solo'">
          <p class="text-label text-muted-foreground">
            {{ t('accounts.firstAdmin') }}
          </p>
          <div class="grid items-end gap-2 sm:grid-cols-[1fr_1fr_auto]">
            <Field v-slot="{ id }" :label="t('accounts.username')">
              <Input :id="id" v-model="first.username" autocomplete="off" />
            </Field>
            <Field v-slot="{ id }" :label="t('accounts.password')">
              <Input :id="id" v-model="first.password" type="password" autocomplete="new-password" />
            </Field>
            <Button variant="primary" @click="switchMode('team')">
              {{ t('accounts.toTeam') }}
            </Button>
          </div>
        </template>
        <div v-else>
          <Button @click="switchMode('solo')">
            {{ t('accounts.toSolo') }}
          </Button>
        </div>
      </CardContent>
    </Card>

    <Card>
      <CardContent class="flex flex-col gap-3">
        <h2 class="text-heading-compact">
          {{ t('accounts.people') }}
        </h2>
        <ul class="flex flex-col gap-1 text-label text-muted-foreground">
          <li v-for="r in ROLES" :key="r">
            {{ t(`accounts.roles.${r}`) }}
          </li>
        </ul>
        <div v-for="a in accounts" :key="a.id" class="flex flex-wrap items-center gap-2">
          <span class="w-40 font-medium">{{ a.username }}</span>
          <NativeSelect class="w-40" :model-value="a.role" :options="roleOptions" :aria-label="t('accounts.role')" @update:model-value="change(a, { role: $event as Role })" />
          <StatusChip :tone="a.active ? 'success' : 'neutral'" :label="a.active ? t('accounts.active') : t('accounts.inactive')" />
          <Button size="sm" @click="change(a, { active: !a.active })">
            {{ a.active ? t('accounts.deactivate') : t('accounts.activate') }}
          </Button>
          <Input v-model="newPassword[a.id]" class="w-44" type="password" autocomplete="new-password" :aria-label="t('accounts.newPassword', { name: a.username })" :placeholder="t('accounts.newPasswordShort')" />
          <Button size="sm" variant="outline" :disabled="(newPassword[a.id] ?? '').length < 8" @click="change(a, { password: newPassword[a.id] })">
            {{ t('accounts.setPassword') }}
          </Button>
        </div>
        <div class="grid items-end gap-2 sm:grid-cols-[1fr_1fr_10rem_auto]">
          <Field v-slot="{ id }" :label="t('accounts.username')">
            <Input :id="id" v-model="added.username" autocomplete="off" />
          </Field>
          <Field v-slot="{ id }" :label="t('accounts.password')">
            <Input :id="id" v-model="added.password" type="password" autocomplete="new-password" />
          </Field>
          <Field v-slot="{ id }" :label="t('accounts.role')">
            <NativeSelect :id="id" v-model="added.role" :options="roleOptions" />
          </Field>
          <Button @click="add">
            {{ t('accounts.add') }}
          </Button>
        </div>
      </CardContent>
    </Card>
  </div>
</template>

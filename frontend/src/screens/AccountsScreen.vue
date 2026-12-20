<script setup lang="ts">
import type { Account, Role } from '@/api'
import { IconUsers, IconUserShield } from '@tabler/icons-vue'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import Field from '@/components/shared/Field.vue'
import NativeSelect from '@/components/shared/NativeSelect.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import { Input } from '@/components/ui/input'
import { api, ApiError } from '@/api'
import { me, refreshMe } from '@/session'

// Solo or team mode, and in team mode the accounts and their roles. Only an Admin sees this screen.
const { t } = useI18n()
const ROLES: Role[] = ['Reader', 'Creator', 'PowerUser', 'Admin']
const roleName = (role: Role) => t(`calc.role.${role.toLowerCase()}`)
const roleOptions = computed(() => ROLES.map(value => ({ value, label: roleName(value) })))

const accounts = ref<Account[]>([])
const first = ref({ username: '', password: '' })
const added = ref<{ username: string, password: string, role: Role }>({ username: '', password: '', role: 'Creator' })
// A new password an Admin types for one account, by account id; cleared once saved.
const newPassword = ref<Record<number, string>>({})

const problem = (error: unknown) => toast.error(error instanceof ApiError ? error.problems.join(' ') : String(error))

async function load() {
  accounts.value = await api.users().catch(() => [])
}
onMounted(load)

async function switchMode(mode: 'solo' | 'team') {
  try {
    await api.setMode(mode, mode === 'team' ? first.value : undefined)
    first.value = { username: '', password: '' }
    toast.success(t('accounts.switched'))
    await refreshMe()
    await load()
  }
  catch (error) {
    problem(error)
  }
}

async function add() {
  try {
    const account = await api.addUser(added.value.username.trim(), added.value.password, added.value.role)
    toast.success(t('accounts.added', { name: account.username }))
    added.value = { username: '', password: '', role: 'Creator' }
    await load()
  }
  catch (error) {
    problem(error)
  }
}

async function change(account: Account, body: { role?: Role, active?: boolean, password?: string }) {
  try {
    await api.changeUser(account.id, body)
    if (body.password)
      newPassword.value[account.id] = ''
    toast.success(t('accounts.changed', { name: account.username }))
  }
  catch (error) {
    problem(error)
  }
  await load()
}
</script>

<template>
  <div class="stack" data-testid="accounts">
    <section class="panel" aria-labelledby="mode-heading">
      <h2 id="mode-heading" class="hic"><IconUserShield class="ic" aria-hidden="true" />{{ t('accounts.mode') }}</h2>
      <p data-testid="mode">{{ me?.mode === 'team' ? t('accounts.team') : t('accounts.solo') }}</p>
      <template v-if="me?.mode === 'solo'">
        <p class="muted">{{ t('accounts.firstAdmin') }}</p>
        <div class="row">
          <Field v-slot="{ id }" :label="t('accounts.username')">
            <Input :id="id" v-model="first.username" autocomplete="off" />
          </Field>
          <Field v-slot="{ id }" :label="t('accounts.password')">
            <Input :id="id" v-model="first.password" type="password" autocomplete="new-password" />
          </Field>
          <button type="button" class="obtn" data-testid="to-team" @click="switchMode('team')">{{ t('accounts.toTeam') }}</button>
        </div>
      </template>
      <button v-else type="button" class="obtn self-start" data-testid="to-solo" @click="switchMode('solo')">{{ t('accounts.toSolo') }}</button>
    </section>

    <section v-if="me?.mode === 'team'" class="panel" aria-labelledby="people-heading">
      <h2 id="people-heading" class="hic"><IconUsers class="ic" aria-hidden="true" />{{ t('accounts.people') }}</h2>
      <ul class="roles">
        <li v-for="r in ROLES" :key="r">{{ t(`accounts.roles.${r.toLowerCase()}`) }}</li>
      </ul>
      <div v-for="a in accounts" :key="a.id" class="acct" :data-account="a.username">
        <span class="aname">{{ a.username }}</span>
        <NativeSelect class="w-44" :model-value="a.role" :options="roleOptions" :aria-label="t('accounts.roleOf', { name: a.username })" @update:model-value="change(a, { role: $event as Role })" />
        <StatusChip :tone="a.active ? 'success' : 'neutral'" :label="a.active ? t('accounts.active') : t('accounts.inactive')" />
        <button type="button" class="obtn" @click="change(a, { active: !a.active })">
          {{ a.active ? t('accounts.deactivate') : t('accounts.activate') }}
        </button>
        <Input v-model="newPassword[a.id]" class="w-44" type="password" autocomplete="new-password" :aria-label="t('accounts.newPassword', { name: a.username })" :placeholder="t('accounts.newPasswordShort')" />
        <button type="button" class="obtn" :disabled="(newPassword[a.id] ?? '').length < 8" @click="change(a, { password: newPassword[a.id] })">
          {{ t('accounts.setPassword') }}
        </button>
      </div>
      <div class="row">
        <Field v-slot="{ id }" :label="t('accounts.username')">
          <Input :id="id" v-model="added.username" autocomplete="off" />
        </Field>
        <Field v-slot="{ id }" :label="t('accounts.password')">
          <Input :id="id" v-model="added.password" type="password" autocomplete="new-password" />
        </Field>
        <Field v-slot="{ id }" :label="t('accounts.role')">
          <NativeSelect :id="id" v-model="added.role" :options="roleOptions" />
        </Field>
        <button type="button" class="obtn" data-testid="add-account" @click="add">{{ t('accounts.add') }}</button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 16px; padding-bottom: 28px; }
.panel { display: flex; flex-direction: column; gap: 10px; background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 20px; min-width: 0; }
.hic { display: flex; align-items: center; gap: 8px; font-size: 17px; font-weight: 700; }
.hic :deep(svg) { color: var(--subtle-foreground); }
.muted { color: var(--muted-foreground); font-size: 14px; }
.row { display: grid; grid-template-columns: repeat(auto-fill, minmax(11rem, 1fr)); gap: 10px; align-items: end; }
.roles { margin: 0; padding-left: 20px; font-size: 14px; color: var(--muted-foreground); }
.acct { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 6px 0; border-top: 1px solid var(--border); }
.aname { min-width: 8rem; font-weight: 600; }
@container (max-width: 700px) { .panel { padding: 14px; border-radius: var(--radius); } }
</style>

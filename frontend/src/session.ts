import type { Me, Role } from './api'
import { computed, ref } from 'vue'
import { api, atLeast, whenSignedOut } from './api'

// Who is using the page. Solo mode answers as one person, Admin; team mode needs a sign-in.
export const me = ref<Me | null>(null)

export const role = computed<Role | null>(() => me.value?.role ?? null)
export const canRun = computed(() => atLeast(role.value, 'Creator'))
export const isConfigurator = computed(() => atLeast(role.value, 'PowerUser'))
export const isAdmin = computed(() => role.value === 'Admin')
// The public demo: the page shows its line, hides Accounts and the mode switch, and keeps changes to one run.
export const isDemo = computed(() => me.value?.demo === true)

export async function refreshMe() {
  me.value = await api.me()
}

whenSignedOut(() => {
  refreshMe().catch(() => {})
})

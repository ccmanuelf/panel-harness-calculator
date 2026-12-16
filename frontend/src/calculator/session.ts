import type { Me } from './types'
import { computed, ref } from 'vue'
import { call, saveToken, whenSignedOut } from './api'

// Who is using the page. Solo mode answers as one person with every role; team mode needs a sign-in.
export const me = ref<Me | null>(null)

export const role = computed(() => me.value?.role ?? null)
export const canRun = computed(() => role.value === 'Creator' || role.value === 'PowerUser' || role.value === 'Admin')
export const isConfigurator = computed(() => role.value === 'PowerUser' || role.value === 'Admin')
export const isAdmin = computed(() => role.value === 'Admin')

export async function refreshMe() {
  me.value = await call<Me>('GET', '/me')
}

whenSignedOut(() => {
  refreshMe().catch(() => {})
})

export async function signIn(username: string, password: string) {
  const answer = await call<{ token: string }>('POST', '/sign-in', { username, password })
  saveToken(answer.token)
  await refreshMe()
}

export async function signOut() {
  try {
    await call('POST', '/sign-out')
  }
  finally {
    saveToken(null)
    await refreshMe()
  }
}

<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import Field from '@/components/shared/Field.vue'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { signIn } from './session'

const { t } = useI18n()
const username = ref('')
const password = ref('')

async function submit() {
  try {
    await signIn(username.value, password.value)
    password.value = ''
  }
  catch (error) {
    toast.error((error as Error).message)
  }
}
</script>

<template>
  <Card class="mx-auto w-full max-w-sm">
    <CardContent>
      <form class="flex flex-col gap-3" @submit.prevent="submit">
        <h2 class="text-heading-compact">
          {{ t('session.title') }}
        </h2>
        <p class="text-body text-muted-foreground">
          {{ t('session.intro') }}
        </p>
        <Field v-slot="{ id }" :label="t('session.username')">
          <Input :id="id" v-model="username" autocomplete="username" />
        </Field>
        <Field v-slot="{ id }" :label="t('session.password')">
          <Input :id="id" v-model="password" type="password" autocomplete="current-password" />
        </Field>
        <Button type="submit" variant="primary">
          {{ t('session.signIn') }}
        </Button>
      </form>
    </CardContent>
  </Card>
</template>

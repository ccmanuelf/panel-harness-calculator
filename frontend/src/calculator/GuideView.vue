<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const { t, tm, rt } = useI18n()
const steps = computed(() => (tm('guide.steps') as unknown[]).map(step => rt(step as Parameters<typeof rt>[0])))
</script>

<template>
  <div class="flex max-w-prose flex-col gap-3 text-body">
    <p>{{ t('guide.intro') }}</p>
    <ol class="list-decimal flex flex-col gap-1 pl-5">
      <li v-for="(step, i) in steps" :key="i">
        {{ step }}
      </li>
    </ol>
    <p>{{ t('guide.formula') }}</p>
    <p>{{ t('guide.example') }}</p>
    <p>{{ t('guide.material') }}</p>
    <p class="text-muted-foreground">
      {{ t('guide.hours') }}
    </p>
  </div>
</template>

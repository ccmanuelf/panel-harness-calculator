<script setup lang="ts">
// A plain select, styled like the Input field, for short lists of fixed choices.
defineProps<{ options: { value: string, label: string }[] }>()
const model = defineModel<string>()
</script>

<template>
  <select
    v-model="model"
    class="h-8 w-full min-w-0 rounded-md border border-input bg-card px-2 py-1 text-base outline-none transition-colors focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-body"
  >
    <option v-for="option in options" :key="option.value" :value="option.value">
      {{ option.label }}
    </option>
  </select>
</template>

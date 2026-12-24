<script setup lang="ts">
import { IconChevronDown } from '@tabler/icons-vue'
import { computed, useAttrs } from 'vue'

// A plain select styled like the inputs. The browser's own list is the most reliable one on every device. On a phone
// a select cuts a long choice short, so there it lies transparent over a box that shows the chosen words whole,
// wrapping when they need more than a line; a tap still opens the browser's list, and the keyboard and a screen
// reader still work the select. A class given goes on the whole control; every other attribute (an id, a label) on
// the select.
defineOptions({ inheritAttrs: false })
const model = defineModel<string>({ required: true })
const props = defineProps<{ options: { value: string, label: string }[] }>()
const attrs = useAttrs()
const rest = computed(() => Object.fromEntries(Object.entries(attrs).filter(([key]) => key !== 'class')))
const chosen = computed(() => props.options.find(o => o.value === model.value)?.label ?? '')
</script>

<template>
  <span class="relative block w-full min-w-0" :class="attrs.class">
    <select
      v-model="model"
      v-bind="rest"
      data-slot="select"
      class="peer h-8 w-full min-w-0 rounded-md border border-input bg-card px-2 text-body outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:opacity-50 @max-[700px]:absolute @max-[700px]:inset-0 @max-[700px]:h-full @max-[700px]:cursor-pointer @max-[700px]:opacity-0"
    >
      <option v-for="option in options" :key="option.value" :value="option.value">
        {{ option.label }}
      </option>
    </select>
    <span
      class="hidden min-h-11 items-center justify-between gap-2 rounded-md border border-input bg-card px-2 py-2 text-body peer-focus-visible:border-ring peer-focus-visible:ring-3 peer-focus-visible:ring-ring/50 @max-[700px]:flex"
      aria-hidden="true"
    ><span class="min-w-0 [overflow-wrap:anywhere]" data-select-text>{{ chosen }}</span><IconChevronDown class="ic" /></span>
  </span>
</template>

<script setup lang="ts">
import type { SavedView } from '@/api'
import { IconGauge, IconMathFunction } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerCard from '@/components/calc/AnswerCard.vue'
import TickBar from '@/components/calc/TickBar.vue'
import { motionAllowed } from '@/composables/useMotion'
import { language } from '@/i18n'
import { reveal } from '@/lib/folds'
import { areaName } from '@/lib/names'
import { plain, shown } from '@/lib/units'
import { mathValue, pluralOf } from '@/lib/view'

// The answer card (rule 11): the units a week the limiting area can build leads; under it, which area limits and how
// many people the demand needs there. The tick bar shows the demand against that capacity.
const props = defineProps<{ view: SavedView | null, empty: string, mathId?: string }>()
const { t } = useI18n()

const r = computed(() => props.view?.result ?? null)
const capacity = computed(() => mathValue(props.view, 'limit_units'))
const value = computed(() => (capacity.value == null ? null : shown(capacity.value, 2, language.value)))
const unit = computed(() => t('answer.unit', pluralOf(capacity.value)))
const limit = computed(() => r.value?.areas.find(a => a.area === r.value?.limit_area) ?? null)
const second = computed(() => {
  if (!r.value || !limit.value)
    return ''
  const needed = limit.value.headcount_needed
  return t('answer.second', {
    area: areaName(limit.value.area, language.value),
    people: t('answer.people', { n: shown(needed, 1, language.value) }, pluralOf(needed)),
    demand: t('answer.demand', { n: plain(r.value.demand, language.value, 2) }, pluralOf(r.value.demand)),
  })
})
// What the numbers are for (Dec 22): the panel or product and its description, as the run names them.
const subject = computed(() => {
  if (!r.value)
    return ''
  const named = [r.value.product, r.value.description].filter(Boolean).join(' · ')
  return named ? t('answer.for', { product: named }) : t('answer.noProduct')
})
const meter = computed(() => r.value && capacity.value
  ? t('answer.meter', { demand: plain(r.value.demand, language.value, 2), capacity: value.value })
  : '')

function seeTheMath() {
  if (!props.mathId)
    return
  // The math starts folded under the answer: open it, then take the reader to it.
  reveal(props.mathId)
  document.getElementById(props.mathId)?.scrollIntoView({ behavior: motionAllowed() ? 'smooth' : 'auto', block: 'start' })
  document.getElementById(`${props.mathId}-heading`)?.focus({ preventScroll: true })
}
</script>

<template>
  <AnswerCard :label="t('answer.label')" :value="value" :unit="unit" :second="second" :empty="empty" :tone="r && capacity != null && r.demand > capacity ? 'warning' : 'normal'">
    <template #icon>
      <IconGauge class="ic" aria-hidden="true" />
    </template>
    <template #note>
      <slot name="note" />
    </template>
    <template #meter>
      <template v-if="meter">
        <TickBar :used="r!.demand" :horizon="capacity!" />
        <p class="meter num" data-testid="answer-meter">{{ meter }}</p>
      </template>
    </template>
    <p v-if="subject" class="subject" data-testid="answer-product">{{ subject }}</p>
    <slot />
    <template #actions>
      <button v-if="value && mathId" type="button" class="hbtn" data-testid="see-math" @click="seeTheMath">
        <IconMathFunction class="ic" aria-hidden="true" />{{ t('calc.seeTheMath') }}
      </button>
      <slot name="actions" />
    </template>
  </AnswerCard>
</template>

<style scoped>
.meter { font-size: 14px; color: var(--muted-foreground); margin: 0 0 4px; }
.subject { font-size: 14px; color: var(--muted-foreground); margin: 8px 0 0; overflow-wrap: anywhere; }
</style>

<script setup lang="ts">
import type { SavedView } from '@/api'
import { IconClock, IconCoin, IconPackage, IconUsers } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { units } from '@/composables/useUnits'
import { language } from '@/i18n'
import { areaName } from '@/lib/names'
import { lengthUnit, shown } from '@/lib/units'
import { mathSum, mathValue, pluralOf } from '@/lib/view'

// Beside the answer: each area as a tile, with the units a week it can build, its hours per unit and the people the
// demand needs there; the limiting area is marked. Under them, what one unit takes: minutes, wire, terminals and tie
// wraps, and for PowerUser and Admin the cost.
const props = defineProps<{ view: SavedView | null }>()
const { t } = useI18n()
const n = (v: number | null | undefined, d: number) => shown(v, d, language.value)
const areas = computed(() => props.view?.result.areas ?? [])
const limit = computed(() => props.view?.result.limit_area ?? null)
const perUnit = computed(() => {
  const v = props.view
  if (!v)
    return []
  const wire = mathValue(v, 'wire_total')
  const terms = mathValue(v, 'terms_total')
  const ties = mathValue(v, 'ties_total') ?? mathSum(v, 'ties_size_')
  const cost = mathValue(v, 'unit_cost')
  return [
    { key: 'wire', icon: IconPackage, label: t('side.wire'), value: n(wire, 2), unit: lengthUnit(units.value) },
    { key: 'terminals', icon: IconPackage, label: t('side.terminals'), value: n(terms, 0), unit: t('side.pieces', pluralOf(terms)) },
    { key: 'ties', icon: IconPackage, label: t('side.ties'), value: n(ties, 0), unit: t('side.pieces', pluralOf(ties)) },
    { key: 'minutes', icon: IconClock, label: t('side.minutes'), value: n(mathValue(v, 'total_min'), 2), unit: 'min' },
    ...(cost != null ? [{ key: 'cost', icon: IconCoin, label: t('side.cost'), value: n(cost, 2), unit: '' }] : []),
  ]
})
</script>

<template>
  <section class="panel" aria-labelledby="areas-heading" data-testid="areas-panel">
    <h2 id="areas-heading" class="hic">
      <IconUsers class="ic" aria-hidden="true" />{{ t('side.title') }}
    </h2>
    <p v-if="!areas.length" class="muted">{{ t('side.empty') }}</p>
    <template v-else>
      <ul class="tiles">
        <li v-for="a in areas" :key="a.area" class="tile" :class="{ limit: a.area === limit }" :data-area="a.area">
          <p class="name">{{ areaName(a.area, language) }}<span v-if="a.area === limit" class="flag">{{ t('side.limit') }}</span></p>
          <p class="buy"><b class="num">{{ n(a.units_per_week, 2) }}</b> {{ t('answer.unit', pluralOf(a.units_per_week)) }}</p>
          <p class="detail num">
            {{ t('side.hours', { h: n(a.hours_per_unit, 4) }) }} · {{ t('answer.people', { n: n(a.headcount_needed, 1) }, pluralOf(a.headcount_needed)) }}
          </p>
        </li>
      </ul>
      <h3 class="sub">{{ t('side.perUnit') }}</h3>
      <ul class="facts">
        <li v-for="f in perUnit" :key="f.key" :data-fact="f.key">
          <component :is="f.icon" class="ic" aria-hidden="true" />
          <span class="fl">{{ f.label }}</span>
          <b class="num">{{ f.value }}</b><span v-if="f.unit" class="fu">{{ f.unit }}</span>
        </li>
      </ul>
    </template>
  </section>
</template>

<style scoped>
.panel { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 18px 20px; min-width: 0; }
.hic { display: flex; align-items: center; gap: 8px; font-size: 17px; font-weight: 700; margin-bottom: 10px; }
.hic :deep(svg) { color: var(--subtle-foreground); }
.muted { color: var(--muted-foreground); font-size: 14px; margin: 0; }
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(13rem, 1fr)); gap: 10px; margin: 0; padding: 0; list-style: none; }
.tile { border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px; background: var(--answer); min-width: 0; }
.tile.limit { border-color: var(--primary); box-shadow: inset 4px 0 0 var(--primary); }
.tile p { margin: 0; }
.name { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-weight: 700; font-size: 15px; }
.flag { font-size: 12px; font-weight: 600; color: var(--primary); border: 1px solid var(--primary); border-radius: 999px; padding: 0 8px; }
.buy { font-size: 15px; color: var(--muted-foreground); }
.buy b { font: 800 30px/1.05 var(--font-display); color: var(--foreground); letter-spacing: -0.02em; }
.detail { font-size: 14px; color: var(--muted-foreground); }
.sub { font-size: 15px; font-weight: 700; margin: 14px 0 6px; }
.facts { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 6px; }
.facts li { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; font-size: 15px; border-top: 1px solid var(--border); padding-top: 6px; }
.facts :deep(svg) { color: var(--subtle-foreground); align-self: center; }
.fl { color: var(--muted-foreground); margin-right: auto; }
.facts b { font-weight: 700; }
.fu { color: var(--muted-foreground); font-size: 14px; }
@container (max-width: 700px) { .panel { padding: 14px; border-radius: var(--radius); } .flag { font-size: 14px; } }
</style>

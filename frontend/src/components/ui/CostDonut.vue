<template>
  <div v-if="total > 0">
    <p class="text-xs font-medium text-line mb-3">{{ title }}</p>
    <div class="flex items-center gap-5">
      <!-- La gráfica es decorativa: la leyenda de al lado ya dice lo mismo en texto -->
      <svg viewBox="0 0 100 100" class="w-28 h-28 shrink-0" aria-hidden="true">
        <circle cx="50" cy="50" :r="RADIUS" fill="none" stroke="currentColor" stroke-width="16" class="text-line/10" />
        <circle
          v-for="arc in arcs"
          :key="arc.label"
          cx="50"
          cy="50"
          :r="RADIUS"
          fill="none"
          :stroke="arc.color"
          stroke-width="16"
          :stroke-dasharray="`${arc.dash} ${CIRCUMFERENCE - arc.dash}`"
          :stroke-dashoffset="-arc.offset"
          transform="rotate(-90 50 50)"
        />
      </svg>
      <ul class="flex-1 min-w-0 space-y-1 text-xs text-line">
        <li v-for="arc in arcs" :key="arc.label" class="flex items-center gap-2">
          <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ backgroundColor: arc.color }" />
          <span class="flex-1 truncate">{{ arc.label }}</span>
          <span class="tabular-nums text-fg">{{ arc.percent < 1 ? '<1' : arc.percent }}%</span>
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

export interface CostSegment {
  label: string
  value: number
  color: string
}

const props = withDefaults(defineProps<{ segments: CostSegment[]; title?: string }>(), {
  title: 'Distribución de costos',
})

const RADIUS = 40
const CIRCUMFERENCE = 2 * Math.PI * RADIUS

const visible = computed(() => props.segments.filter((s) => s.value > 0))
const total = computed(() => visible.value.reduce((sum, s) => sum + s.value, 0))

const arcs = computed(() => {
  let offset = 0
  return visible.value.map((s) => {
    const dash = (s.value / total.value) * CIRCUMFERENCE
    const arc = { ...s, dash, offset, percent: (s.value / total.value) * 100 < 1 ? 0 : Math.round((s.value / total.value) * 100) }
    offset += dash
    return arc
  })
})
</script>

<template>
  <p v-if="perHour !== null" :class="['text-xs mt-0.5 inline-flex items-center gap-1', ok ? 'text-success' : 'text-danger']">
    {{ formatMXN(perHour) }} por hora de impresora
    <span v-if="!ok">· abajo del mínimo de {{ formatMXN(MIN_PROFIT_PER_HOUR) }}/h</span>
    <InfoTooltip
      :text="`Ganancia ÷ horas de impresión. Tu regla (docs/business/07-market-ceiling.md) pide al menos ${formatMXN(MIN_PROFIT_PER_HOUR)} por hora: la A1 es un recurso limitado y esas horas valen más en otro trabajo. Si no llega, sube el precio hacia el techo de mercado u optimiza la impresión.`"
    />
  </p>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { formatMXN } from '@/utils/formatters'

// Mínimo de la regla de techo de mercado (decisión del dueño, 2026-12-21).
// ponytail: constante aquí; pasarla a Configuración si se vuelve a cambiar seguido.
const MIN_PROFIT_PER_HOUR = 30

const props = defineProps<{ profit: string | number; hours: string | number }>()

const perHour = computed(() => {
  const hours = Number(props.hours)
  return hours > 0 ? Number(props.profit) / hours : null
})
const ok = computed(() => perHour.value !== null && perHour.value >= MIN_PROFIT_PER_HOUR)
</script>

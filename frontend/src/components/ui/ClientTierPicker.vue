<template>
  <div role="group" aria-label="Tipo de cliente">
    <p class="flex items-center gap-1 text-xs text-line mb-1">
      Tipo de cliente
      <InfoTooltip text="Cuánta ganancia le sumas al costo según quién te compra. Los tipos y sus porcentajes se cambian en Configuración → Tipos de cliente." />
    </p>
    <div class="flex flex-wrap gap-2">
      <button
        v-for="tier in tiers"
        :key="tier.name"
        type="button"
        :aria-pressed="isActive(tier.margin)"
        :class="[
          'px-3 py-1.5 rounded-lg text-xs font-medium transition-colors',
          isActive(tier.margin)
            ? 'bg-brand text-accent-ink'
            : 'bg-surface text-line border border-line/20 hover:text-fg',
        ]"
        @click="emit('update:modelValue', String(Number(tier.margin)))"
      >{{ tier.name }} · {{ Number(tier.margin) }}%</button>
    </div>
    <p v-if="isCustom" class="text-[11px] text-line/70 mt-1">
      Margen personalizado ({{ modelValue }}%). Elige un tipo de cliente para volver a un margen fijo.
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import InfoTooltip from './InfoTooltip.vue'

export interface ClientTierOption {
  name: string
  margin: number | string
}

// tiers viene de Configuración → Tipos de cliente (activos, en su orden).
const props = defineProps<{ modelValue: string; tiers: ClientTierOption[] }>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

function isActive(margin: number | string): boolean {
  return props.modelValue !== '' && Number(props.modelValue) === Number(margin)
}

const isCustom = computed(() => props.modelValue !== '' && !props.tiers.some((t) => isActive(t.margin)))
</script>

<template>
  <div role="group" aria-label="Nivel de acabado">
    <p class="flex items-center gap-1 text-xs text-line mb-1">
      Nivel de acabado
      <InfoTooltip text="Qué tanto trabajo lleva la pieza después de imprimirla. 0 y 1 no cobran consumibles; 2, 3 y 4 cobran lija, primer o pintura. 3 y 4 suman 10% de merma y días de secado a la entrega. Al elegir uno se llenan los minutos típicos de Post-procesado." />
    </p>
    <div class="flex flex-wrap gap-2">
      <button
        v-for="level in FINISH_LEVELS"
        :key="level.value"
        type="button"
        :aria-pressed="modelValue === level.value"
        :title="level.includes"
        :class="[
          'px-3 py-1.5 rounded-lg text-xs font-medium transition-colors',
          modelValue === level.value
            ? 'bg-brand text-accent-ink'
            : 'bg-surface text-line border border-line/20 hover:text-fg',
        ]"
        @click="emit('update:modelValue', level.value)"
      >{{ level.value }} · {{ level.label }}</button>
    </div>
    <p class="text-[11px] text-line/70 mt-1">
      {{ current.includes }}. Tiempo típico {{ current.time }}.
      <template v-if="current.value >= 3"> Suma 10% de merma; avisa al cliente del secado.</template>
    </p>
    <p v-if="colorCount > 1 && modelValue >= 3" class="text-[11px] text-warning mt-1" role="status">
      El archivo ya sale en {{ colorCount }} colores: normalmente no hace falta primer ni pintura. Revisa si de verdad la vas a pintar.
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import InfoTooltip from './InfoTooltip.vue'

// colorCount: colores del .gcode.3mf leído (0 = no se ha leído ninguno).
const props = withDefaults(defineProps<{ modelValue: number; colorCount?: number }>(), { colorCount: 0 })
const emit = defineEmits<{ 'update:modelValue': [value: number] }>()

const current = computed(() => FINISH_LEVELS[props.modelValue] ?? FINISH_LEVELS[0]!)
</script>

<script lang="ts">
// Niveles de acabado (decisión del dueño, 2026-11-18). El backend aplica los
// consumibles y la merma (FINISH_CONSUMABLE_FACTOR en quotes/services.py);
// suggestedMinutes precarga la mano de obra de "Post-procesado" (pieza chica/mediana).
export interface FinishLevel {
  value: number
  label: string
  includes: string
  time: string
  suggestedMinutes: number
}

export const FINISH_LEVELS: FinishLevel[] = [
  { value: 0, label: 'Crudo', includes: 'Solo retirar de la cama', time: '1–2 min', suggestedMinutes: 2 },
  { value: 1, label: 'Básico', includes: 'Soportes, brim, hilos y rebabas', time: '5–15 min', suggestedMinutes: 10 },
  { value: 2, label: 'Estándar', includes: 'Básico + lijado ligero en zonas visibles', time: '15–45 min', suggestedMinutes: 30 },
  { value: 3, label: 'Premium', includes: 'Lijado completo + primer (2–3 ciclos)', time: '1–3 h + secado', suggestedMinutes: 120 },
  { value: 4, label: 'Pintado', includes: 'Premium + pintura + barniz', time: '2–6 h + 24–48 h de secado', suggestedMinutes: 240 },
]

export function suggestedFinishMinutes(level: number): number {
  return FINISH_LEVELS[level]?.suggestedMinutes ?? 0
}

// Quitar soportes: ~5 min por pieza, "o más, depende la pieza" (dato del dueño, 2026-12-22).
export const SUPPORT_MINUTES_PER_PIECE = 5

/**
 * Minutos sugeridos de "Post-procesado": los del nivel, o 5 min por cada pieza con soportes
 * si eso da más (20 fichas con soportes no se limpian en 10 min).
 * ponytail: el mayor de los dos, no la suma; es un piso, el admin lo sube a mano si la pieza es difícil.
 */
export function finishMinutes(level: number, supportPieces: number): number {
  const base = suggestedFinishMinutes(level)
  return level >= 1 ? Math.max(base, supportPieces * SUPPORT_MINUTES_PER_PIECE) : base
}
</script>

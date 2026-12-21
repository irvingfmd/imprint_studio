<template>
  <div v-if="message" :class="['rounded-lg px-4 py-3 text-sm flex items-start gap-2', variantClass]">
    <component :is="icon" class="w-4 h-4 shrink-0 mt-0.5" />
    <span>{{ message }}</span>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { IconXCircle, IconCheckCircle, IconExclamationTriangle, IconInformationCircle } from './icons'

const props = withDefaults(defineProps<{
  message?: string
  variant?: 'error' | 'success' | 'warning' | 'info'
}>(), { variant: 'error' })

const variantClass = computed(() => ({
  error: 'bg-red-100 border border-red-300 text-red-700',
  success: 'bg-green-100 border border-green-300 text-green-700',
  warning: 'bg-yellow-100 border border-yellow-300 text-yellow-700',
  // "info" es neutral (no naranja: ese acento se reserva para CTA/énfasis; no azul: fuera de la paleta de marca)
  info: 'bg-line/10 border border-line/30 text-fg',
}[props.variant]))

const icon = computed(() => ({ error: IconXCircle, success: IconCheckCircle, warning: IconExclamationTriangle, info: IconInformationCircle }[props.variant]))
</script>

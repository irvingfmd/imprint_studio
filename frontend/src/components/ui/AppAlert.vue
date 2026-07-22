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
  error: 'bg-red-900/40 border border-red-800 text-red-300',
  success: 'bg-green-900/40 border border-green-800 text-green-300',
  warning: 'bg-yellow-900/40 border border-yellow-800 text-yellow-300',
  // "info" es neutral (no naranja: ese acento se reserva para CTA/énfasis; no azul: fuera de la paleta de marca)
  info: 'bg-line/10 border border-line/30 text-white',
}[props.variant]))

const icon = computed(() => ({ error: IconXCircle, success: IconCheckCircle, warning: IconExclamationTriangle, info: IconInformationCircle }[props.variant]))
</script>

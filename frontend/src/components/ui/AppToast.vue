<template>
  <div class="fixed top-4 right-4 z-[100] flex flex-col gap-2 pointer-events-none">
    <TransitionGroup name="toast">
      <div
        v-for="toast in toasts"
        :key="toast.id"
        :class="['pointer-events-auto flex items-center gap-2 px-4 py-3 rounded-xl text-sm shadow-xl border max-w-xs', variantClass(toast.variant)]"
      >
        <component :is="icon(toast.variant)" class="w-4 h-4 shrink-0" />
        <span>{{ toast.message }}</span>
      </div>
    </TransitionGroup>
  </div>
</template>

<script setup lang="ts">
import { useToast } from '@/composables/useToast'
import { IconCheckCircle, IconXCircle, IconInformationCircle } from './icons'

const { toasts } = useToast()

function variantClass(v: string) {
  return {
    success: 'bg-green-900/90 border-green-800 text-green-300',
    error: 'bg-red-900/90 border-red-800 text-red-300',
    info: 'bg-line/10 border-line/30 text-white',
  }[v] ?? 'bg-surface border-line/20 text-white'
}

function icon(v: string) {
  return { success: IconCheckCircle, error: IconXCircle, info: IconInformationCircle }[v] ?? IconInformationCircle
}
</script>

<style scoped>
.toast-enter-active,
.toast-leave-active {
  transition: all 0.3s ease;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateX(110%);
}
</style>

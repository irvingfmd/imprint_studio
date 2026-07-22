<template>
  <div>
    <label v-if="label" :for="inputId" class="flex items-center gap-1 text-sm font-medium text-line mb-1.5">
      {{ label }}
      <InfoTooltip v-if="tooltip" :text="tooltip" />
    </label>
    <input
      :id="inputId"
      v-bind="$attrs"
      :value="modelValue"
      :type="type"
      :placeholder="placeholder"
      :disabled="disabled"
      :class="[
        'w-full rounded-lg bg-surface border text-white placeholder-line/50',
        'px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand',
        'disabled:opacity-50 disabled:cursor-not-allowed transition-colors',
        error ? 'border-red-500' : 'border-line/20 focus:border-brand',
      ]"
      @input="$emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <p v-if="error" class="mt-1 text-xs text-red-400">{{ error }}</p>
  </div>
</template>

<script setup lang="ts">
import { useId } from 'vue'
import InfoTooltip from './InfoTooltip.vue'

withDefaults(defineProps<{
  modelValue?: string | number
  label?: string
  tooltip?: string
  type?: string
  placeholder?: string
  disabled?: boolean
  error?: string
}>(), {
  type: 'text',
})

defineEmits<{ 'update:modelValue': [value: string] }>()

const inputId = useId()
</script>

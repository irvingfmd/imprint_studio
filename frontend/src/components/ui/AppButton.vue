<template>
  <button
    :type="type"
    :disabled="disabled || loading"
    :class="[baseClass, variantClass, sizeClass, 'disabled:opacity-50 disabled:cursor-not-allowed transition-colors']"
    v-bind="$attrs"
  >
    <span v-if="loading" class="inline-block w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin mr-2" />
    <slot />
  </button>
</template>

<script setup lang="ts">
const props = withDefaults(defineProps<{
  variant?: 'primary' | 'secondary' | 'danger' | 'ghost'
  size?: 'sm' | 'md' | 'lg'
  type?: 'button' | 'submit' | 'reset'
  loading?: boolean
  disabled?: boolean
}>(), {
  variant: 'primary',
  size: 'md',
  type: 'button',
  loading: false,
  disabled: false,
})

const baseClass = 'inline-flex items-center justify-center font-medium rounded-lg focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-cream'

const variantClass = {
  primary: 'bg-brand hover:bg-brand/90 text-accent-ink focus:ring-brand',
  secondary: 'bg-line/10 hover:bg-line/20 text-fg focus:ring-line/40',
  // El botón "danger" siempre usa una tarjeta roja fija (no depende del
  // tema) — su texto se queda blanco literal, nunca text-fg, porque el
  // contraste (blanco sobre red-600 ≈ 4.8:1) ya está calculado para ese
  // fondo específico, no para el fondo de la página.
  danger: 'bg-red-600 hover:bg-red-700 text-white focus:ring-red-500',
  ghost: 'bg-transparent hover:bg-line/10 text-line hover:text-fg focus:ring-line/40',
}[props.variant]

const sizeClass = {
  sm: 'px-3 py-1.5 text-sm',
  md: 'px-4 py-2 text-sm',
  lg: 'px-6 py-3 text-base',
}[props.size]
</script>

<template>
  <span
    ref="trigger"
    class="relative inline-flex items-center align-middle"
    tabindex="0"
    role="button"
    aria-label="Más información"
    :aria-describedby="open ? id : undefined"
    @pointerenter="$event.pointerType === 'mouse' && show()"
    @pointerleave="$event.pointerType === 'mouse' && hide()"
    @focus="show"
    @blur="hide"
    @click.prevent.stop="toggle"
    @keydown.esc="hide"
  >
    <svg class="w-3.5 h-3.5 text-line/70 hover:text-line cursor-help transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
      <path stroke-linecap="round" stroke-linejoin="round" d="M11.25 11.25l.041-.02a.75.75 0 011.063.852l-.708 2.836a.75.75 0 001.063.853l.041-.021M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-9-3.75h.008v.008H12V8.25z" />
    </svg>
    <!-- Posición fija calculada: nunca se sale de la pantalla, ni en celular -->
    <Teleport to="body">
      <span
        v-if="open"
        :id="id"
        role="tooltip"
        class="fixed z-[90] text-xs font-normal normal-case bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 shadow-lg pointer-events-none"
        :style="style"
      >
        {{ text }}
      </span>
    </Teleport>
  </span>
</template>

<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'

defineProps<{ text: string }>()

const id = `tip-${Math.random().toString(36).slice(2, 9)}`
const trigger = ref<HTMLElement>()
const open = ref(false)
const style = ref<Record<string, string>>({})

const MARGIN = 8

function show() {
  const el = trigger.value
  if (!el) return
  const r = el.getBoundingClientRect()
  const vw = window.innerWidth
  const width = Math.min(240, vw - MARGIN * 2)
  const left = Math.min(Math.max(r.left, MARGIN), vw - width - MARGIN)
  // Arriba del ícono si hay espacio; si no, abajo.
  const vertical: Record<string, string> = r.top > 140
    ? { bottom: `${window.innerHeight - r.top + 4}px` }
    : { top: `${r.bottom + 4}px` }
  style.value = { width: `${width}px`, left: `${left}px`, ...vertical }
  open.value = true
  shownAt = Date.now()
  window.addEventListener('scroll', hide, { capture: true, once: true })
}

// En celular un toque dispara mouseenter/focus y luego click: ese click no debe cerrarlo.
let shownAt = 0
function toggle() {
  if (open.value && Date.now() - shownAt > 400) hide()
  else show()
}

function hide() {
  open.value = false
  window.removeEventListener('scroll', hide, { capture: true })
}

onBeforeUnmount(() => window.removeEventListener('scroll', hide, { capture: true }))
</script>

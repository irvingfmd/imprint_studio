<template>
  <span class="relative group/tip inline-flex items-center align-middle">
    <svg class="w-3.5 h-3.5 text-line/70 hover:text-line cursor-help transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
      <path stroke-linecap="round" stroke-linejoin="round" d="M11.25 11.25l.041-.02a.75.75 0 011.063.852l-.708 2.836a.75.75 0 001.063.853l.041-.021M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-9-3.75h.008v.008H12V8.25z" />
    </svg>
    <span
      class="absolute bottom-full left-0 mb-1 w-60 text-xs font-normal normal-case bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 hidden group-hover/tip:block z-20"
    >
      {{ text }}
    </span>
  </span>
</template>

<script setup lang="ts">
defineProps<{ text: string }>()
</script>

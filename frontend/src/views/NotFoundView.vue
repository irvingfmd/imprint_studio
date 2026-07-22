<template>
  <div class="min-h-screen bg-cream flex items-center justify-center p-6">
    <div class="text-center max-w-md">
      <p class="text-7xl font-bold text-line/30 mb-4">404</p>
      <h1 class="text-xl font-semibold text-white mb-2">Página no encontrada</h1>
      <p class="text-line text-sm mb-8">La página que buscas no existe o fue movida.</p>
      <RouterLink
        to="/"
        class="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-brand hover:bg-brand/90 text-accent-ink text-sm font-medium transition-colors"
      >
        ← Volver al inicio
      </RouterLink>
    </div>
  </div>
</template>

<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getFAQs, type FAQ } from '../services/faqService'

const faqs = ref<FAQ[]>([])
const loading = ref(true)
const expandedId = ref<string | null>(null)

function toggle(id: string) {
  expandedId.value = expandedId.value === id ? null : id
}

onMounted(async () => {
  try {
    faqs.value = await getFAQs()
  } catch {
    // silencioso — se muestra estado vacío
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <main class="min-h-screen bg-cream text-fg">
    <div class="w-full px-4 sm:px-6 lg:px-10 py-12">
      <!-- Header -->
      <div class="text-center mb-10">
        <div class="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-brand mb-4">
          <svg class="w-7 h-7 text-accent-ink" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <h1 class="text-2xl font-semibold">Preguntas Frecuentes</h1>
        <p class="text-line text-sm mt-1">Todo lo que necesitas saber sobre nuestro servicio de impresión 3D</p>
      </div>

      <!-- Loading -->
      <div v-if="loading" class="text-center text-line py-12">
        Cargando...
      </div>

      <!-- Estado vacío -->
      <div v-else-if="faqs.length === 0" class="text-center text-line/70 py-12">
        <p>No hay preguntas frecuentes disponibles en este momento.</p>
      </div>

      <!-- Lista de FAQs -->
      <div v-else class="grid gap-3 lg:grid-cols-2 items-start">
        <div
          v-for="faq in faqs"
          :key="faq.id"
          class="bg-surface rounded-lg border border-line/20 overflow-hidden"
        >
          <button
            class="w-full text-left px-5 py-4 flex items-center justify-between gap-3 hover:bg-line/5 transition-colors cursor-pointer"
            :aria-expanded="expandedId === faq.id"
            :aria-controls="`faq-answer-${faq.id}`"
            @click="toggle(faq.id)"
          >
            <span class="font-medium text-sm">{{ faq.question }}</span>
            <svg
              class="w-5 h-5 text-line shrink-0 transition-transform duration-200"
              :class="{ 'rotate-180': expandedId === faq.id }"
              fill="none" viewBox="0 0 24 24" stroke="currentColor"
            >
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
            </svg>
          </button>
          <div
            v-if="expandedId === faq.id"
            :id="`faq-answer-${faq.id}`"
            class="px-5 pb-4 text-line text-sm whitespace-pre-line border-t border-line/20 pt-3"
          >
            {{ faq.answer }}
          </div>
        </div>
      </div>

      <!-- Link de regreso -->
      <div class="text-center mt-10 space-y-2">
        <router-link to="/admin/dashboard" class="block text-brand hover:text-brand/80 text-sm">
          ← Volver al inicio
        </router-link>
        <router-link to="/policies" class="block text-line/70 hover:text-line text-xs">
          Políticas y restricciones
        </router-link>
      </div>
    </div>
  </main>
</template>

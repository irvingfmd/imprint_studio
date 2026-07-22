<template>
  <div class="min-h-screen bg-ink flex items-center justify-center px-4">
    <div class="w-full max-w-md">
      <div class="text-center mb-8">
        <div class="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-brand mb-4">
          <svg class="w-7 h-7 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
          </svg>
        </div>
        <h1 class="text-2xl font-black text-white uppercase tracking-wide">Imprint Studio</h1>
        <p class="text-white/50 text-sm mt-1">Impresión 3D personalizada</p>
      </div>
      <RouterView />
      <div class="text-center mt-6">
        <router-link to="/faq" class="text-white/50 hover:text-brand text-sm">
          Preguntas Frecuentes
        </router-link>
      </div>
    </div>
  </div>
</template>

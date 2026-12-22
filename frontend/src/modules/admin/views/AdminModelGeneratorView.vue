<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="mb-6">
      <h1 class="text-xl font-semibold text-fg">Generar modelo 3D</h1>
      <p class="text-line text-sm mt-0.5">
        Sube una foto o dibujo de un objeto y Hunyuan3D lo convierte en un STL. Corre en tu tarjeta de video, sin internet.
      </p>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <section class="bg-surface rounded-xl p-4 sm:p-5" aria-labelledby="input-title">
        <h2 id="input-title" class="text-sm font-semibold text-fg mb-1">Imágenes</h2>
        <p class="text-line/70 text-xs mb-3">
          Un solo objeto, fondo liso, misma distancia y altura de cámara en todas. El frente es obligatorio;
          con las 4 vistas el modelo ya no adivina la parte de atrás ni los lados.
        </p>

        <!-- En cruz, como se ve el objeto: lados a los costados del frente, atrás abajo -->
        <div class="grid grid-cols-3 gap-2 sm:gap-3">
          <div v-for="v in VIEWS" :key="v.key" :class="['min-w-0', v.cell]">
            <label :for="`view-${v.key}`" class="block text-xs text-line mb-1">
              {{ v.label }}<span v-if="v.key === 'front'" class="text-danger"> *</span>
            </label>
            <p class="text-[11px] leading-tight text-line/70 mb-1">{{ v.hint }}</p>
            <label
              :for="`view-${v.key}`"
              class="relative grid place-items-center aspect-square rounded-lg bg-ink border border-dashed border-line/30 hover:border-brand cursor-pointer overflow-hidden"
            >
              <img v-if="views[v.key]" :src="views[v.key]!.preview" :alt="`Vista ${v.label.toLowerCase()}`" class="w-full h-full object-contain" />
              <span v-else class="text-line/70 text-xs">Elegir</span>
            </label>
            <input
              :id="`view-${v.key}`"
              type="file"
              accept="image/png,image/jpeg,image/webp"
              class="sr-only"
              @change="onFile(v.key, $event)"
            />
            <button
              v-if="views[v.key]"
              type="button"
              class="text-xs text-line/70 hover:text-fg mt-1"
              :aria-label="`Quitar vista ${v.label.toLowerCase()}`"
              @click="views[v.key] = null"
            >Quitar</button>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-4">
          <div>
            <label for="model-size" class="block text-xs text-line mb-1">Altura final (mm)</label>
            <input id="model-size" v-model.number="sizeMm" type="number" min="5" max="256" step="1" :class="inputCls" />
          </div>
          <div>
            <label for="model-quality" class="block text-xs text-line mb-1">Detalle</label>
            <select id="model-quality" v-model="quality" :class="inputCls">
              <option value="high">Alta (≈1 min)</option>
              <option value="normal">Normal (un poco más rápido)</option>
              <option value="max">Máxima (≈5 min, más detalle)</option>
            </select>
          </div>
          <div>
            <label for="model-seed" class="block text-xs text-line mb-1">Variante (semilla)</label>
            <input id="model-seed" v-model.number="seed" type="number" min="0" :class="inputCls" />
          </div>
        </div>

        <span :title="disabledReason" class="inline-block mt-4">
          <button
            type="button"
            class="px-4 py-2 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            :disabled="!!disabledReason"
            @click="generate"
          >{{ loading ? 'Generando…' : 'Generar modelo' }}</button>
        </span>

        <p v-if="error" class="text-danger text-sm mt-3" role="alert">{{ error }}</p>
      </section>

      <section class="bg-surface rounded-xl p-4 sm:p-5 flex flex-col" aria-labelledby="result-title">
        <h2 id="result-title" class="text-sm font-semibold text-fg mb-3">Resultado</h2>
        <div v-if="loading" class="flex-1 grid place-items-center text-line text-sm min-h-64">
          Generando modelo… ({{ elapsed }} s)
        </div>
        <template v-else-if="stlUrl">
          <StlViewer :url="stlUrl" height="360px" />
          <div class="flex flex-wrap gap-2 mt-3">
            <a
              :href="stlUrl"
              :download="downloadName"
              class="px-4 py-2 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors"
            >Descargar STL</a>
          </div>
          <p class="text-line/70 text-xs mt-2">
            Ya sale a escala, cerrado, con base plana y el logo de Tonko grabado en el pie más grande (si el pie mide menos de 8 mm no lleva logo).
          </p>
        </template>
        <div v-else class="flex-1 grid place-items-center text-line/70 text-sm min-h-64 text-center">
          Aquí aparecerá el modelo generado
        </div>
      </section>
    </div>

    <ModelPartsSplitter v-if="stlUrl && !loading" :stl-url="stlUrl" :height-mm="generatedSizeMm" :base-name="downloadName.replace(/\.stl$/, '')" class="mt-6" />
    <ModelSocialKit v-if="stlUrl && !loading" :stl-url="stlUrl" :height-mm="generatedSizeMm" :default-name="fileName" class="mt-6" />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onBeforeUnmount } from 'vue'
import StlViewer from '@/components/ui/StlViewer.vue'
import ModelPartsSplitter from '@/components/ui/ModelPartsSplitter.vue'
import ModelSocialKit from '@/components/ui/ModelSocialKit.vue'

const inputCls = 'w-full bg-ink border border-line/30 rounded-lg px-3 py-2 text-sm text-fg'

type ViewKey = 'front' | 'left' | 'back' | 'right'
// Hunyuan3D-2mv solo entiende estas 4 vistas (MVImageProcessorV2: frente, +90°, atrás, +270°);
// 45°, arriba y abajo no tienen lugar en el modelo, por eso no se piden.
const VIEWS: { key: ViewKey; label: string; hint: string; cell: string }[] = [
  { key: 'left', label: 'Izquierda', hint: 'Gíralo 90°: su lado izquierdo', cell: 'col-start-1 row-start-1' },
  { key: 'front', label: 'Frente', hint: 'De frente, a la altura del objeto', cell: 'col-start-2 row-start-1' },
  { key: 'right', label: 'Derecha', hint: 'Gíralo 90°: su lado derecho', cell: 'col-start-3 row-start-1' },
  { key: 'back', label: 'Atrás', hint: 'Gíralo 180°: la espalda', cell: 'col-start-2 row-start-2' },
]
const views = reactive<Record<ViewKey, { preview: string; base64: string } | null>>({ front: null, left: null, back: null, right: null })
const fileName = ref('')
const quality = ref<'normal' | 'high' | 'max'>('max')
const seed = ref(1234)
const sizeMm = ref<number | ''>('')
const generatedSizeMm = ref(0)
const disabledReason = computed(() => {
  if (loading.value) return 'Generando, espera…'
  if (!views.front) return 'Primero elige la imagen de frente'
  if (!sizeMm.value || sizeMm.value < 5 || sizeMm.value > 256) return 'Escribe la altura final entre 5 y 256 mm'
  return ''
})
const loading = ref(false)
const elapsed = ref(0)
const error = ref('')
const stlUrl = ref('')
const downloadName = ref('modelo.stl')

function onFile(key: ViewKey, e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (key === 'front') fileName.value = file.name.replace(/\.[^.]+$/, '')
  const reader = new FileReader()
  reader.onload = () => {
    const url = String(reader.result)
    views[key] = { preview: url, base64: url.split(',')[1] ?? '' }
  }
  reader.readAsDataURL(file)
  input.value = ''
}

async function generate() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  elapsed.value = 0
  const timer = setInterval(() => elapsed.value++, 1000)
  try {
    const res = await fetch('/hunyuan/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        images: Object.fromEntries(VIEWS.filter((v) => views[v.key]).map((v) => [v.key, views[v.key]!.base64])),
        type: 'stl', octree_resolution: quality.value === 'normal' ? 256 : 380, quality: quality.value, seed: seed.value, size_mm: sizeMm.value }),
    })
    if (!res.ok) throw new Error(res.status === 502 || res.status === 504 ? 'offline' : 'failed')
    if (stlUrl.value) URL.revokeObjectURL(stlUrl.value)
    stlUrl.value = URL.createObjectURL(await res.blob())
    downloadName.value = `${fileName.value || 'modelo'}.stl`
    generatedSizeMm.value = Number(sizeMm.value)
  } catch (err) {
    error.value = err instanceof Error && err.message === 'failed'
      ? 'No se pudo generar el modelo. Prueba con otra imagen (un solo objeto, fondo liso).'
      : 'El generador no está encendido. Arráncalo con tools\\hunyuan3d\\start.bat en print-automation.'
  } finally {
    clearInterval(timer)
    loading.value = false
  }
}

onBeforeUnmount(() => { if (stlUrl.value) URL.revokeObjectURL(stlUrl.value) })
</script>

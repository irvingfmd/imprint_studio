<template>
  <section class="bg-surface rounded-xl p-4 sm:p-5" aria-labelledby="social-title">
    <h2 id="social-title" class="text-sm font-semibold text-fg mb-1">Contenido para publicar</h2>
    <p class="text-line/70 text-xs mb-4">
      Fotos del modelo y textos listos para Marketplace, Instagram y Facebook. Ajusta los datos y copia o descarga.
    </p>

    <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
      <div>
        <label for="social-name" class="block text-xs text-line mb-1">Nombre del producto</label>
        <input id="social-name" v-model="name" type="text" maxlength="60" :class="inputCls" placeholder="Ej. Ajolote con sudadera" />
      </div>
      <div>
        <label for="social-price" class="block text-xs text-line mb-1">Precio (MXN, opcional)</label>
        <input id="social-price" v-model.number="price" type="number" min="0" step="1" :class="inputCls" />
      </div>
      <div>
        <label for="social-color" class="block text-xs text-line mb-1">Color del modelo en la foto</label>
        <select id="social-color" v-model="modelColor" :class="inputCls">
          <option v-for="c in MODEL_COLORS" :key="c.hex" :value="c.hex">{{ c.label }}</option>
        </select>
      </div>
      <div>
        <label for="social-bg" class="block text-xs text-line mb-1">Fondo de la foto</label>
        <select id="social-bg" v-model="background" :class="inputCls">
          <option v-for="b in BACKGROUNDS" :key="b.hex" :value="b.hex">{{ b.label }}</option>
        </select>
      </div>
    </div>

    <div class="flex flex-wrap gap-2 mt-4">
      <button
        type="button"
        class="px-4 py-2 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        :disabled="rendering"
        :title="rendering ? 'Creando las fotos, espera…' : ''"
        @click="createPhotos"
      >{{ rendering ? 'Creando fotos…' : photos.length ? 'Volver a crear fotos' : 'Crear fotos' }}</button>
      <button
        v-if="photos.length"
        type="button"
        class="px-4 py-2 rounded-lg border border-line/40 text-fg text-sm font-medium hover:border-brand transition-colors"
        @click="downloadAll"
      >Descargar las 4 fotos</button>
    </div>

    <div v-if="photos.length" class="grid grid-cols-2 xl:grid-cols-4 gap-3 mt-4">
      <figure v-for="p in photos" :key="p.slug" class="min-w-0">
        <img :src="p.dataUrl" :alt="`${name || 'Modelo'}, vista ${p.label.toLowerCase()}`" class="w-full aspect-square rounded-lg object-cover" />
        <figcaption class="flex flex-wrap items-center justify-between gap-1 mt-1">
          <span class="text-xs text-line">{{ p.label }}</span>
          <a :href="p.dataUrl" :download="photoName(p)" class="text-xs text-fg underline hover:text-brand">Descargar</a>
        </figcaption>
      </figure>
    </div>

    <div class="grid grid-cols-1 xl:grid-cols-2 gap-4 mt-6">
      <div v-for="t in texts" :key="t.id" class="min-w-0">
        <div class="flex flex-wrap items-center justify-between gap-2 mb-1">
          <label :for="`social-text-${t.id}`" class="text-xs text-line">{{ t.label }}</label>
          <button type="button" class="text-xs text-fg underline hover:text-brand" @click="copy(t.value)">Copiar</button>
        </div>
        <textarea :id="`social-text-${t.id}`" :value="t.value" readonly rows="12" :class="[inputCls, 'font-mono text-xs leading-relaxed']" />
      </div>
    </div>
    <p class="text-line/70 text-xs mt-2">
      La licencia de Hunyuan3D pide indicar que el modelo se generó con IA cuando publicas sus imágenes; por eso los textos lo mencionan.
      Si publicas fotos de la pieza ya impresa, puedes quitar esa línea.
    </p>
  </section>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { renderModelPhotos, type ModelPhoto } from '@/utils/modelPhotos'
import { fileBaseName, formatMXN } from '@/utils/formatters'
import { getBusinessConfig } from '@/modules/admin/services/adminService'
import { useToast } from '@/composables/useToast'

const props = defineProps<{ stlUrl: string; heightMm: number; defaultName: string }>()
const toast = useToast()
const inputCls = 'w-full bg-ink border border-line/30 rounded-lg px-3 py-2 text-sm text-fg'

// Colores del AMS y de la marca
const MODEL_COLORS = [
  { label: 'Blanco', hex: '#f2f2f2' },
  { label: 'Negro', hex: '#2a2a2a' },
  { label: 'Morado', hex: '#7b3fa0' },
  { label: 'Verde', hex: '#2e8b57' },
  { label: 'Rojo', hex: '#c62828' },
  { label: 'Coral Tonko', hex: '#ff6f61' },
  { label: 'Cobalto Tonko', hex: '#2b4eff' },
]
const BACKGROUNDS = [
  { label: 'Crema', hex: '#f6f0e4' },
  { label: 'Blanco', hex: '#ffffff' },
  { label: 'Lima', hex: '#d4f34a' },
  { label: 'Tinta', hex: '#17172b' },
]

const name = ref(props.defaultName)
const price = ref<number | ''>('')
const modelColor = ref(MODEL_COLORS[0]!.hex)
const background = ref(BACKGROUNDS[0]!.hex)
const photos = ref<ModelPhoto[]>([])
const rendering = ref(false)
const whatsapp = ref('')

onMounted(async () => {
  try {
    whatsapp.value = (await getBusinessConfig()).whatsapp_number || ''
  } catch {
    // Sin WhatsApp configurado los textos piden escribir por mensaje privado
  }
})

watch(() => props.stlUrl, () => { photos.value = [] })

async function createPhotos() {
  if (rendering.value) return
  rendering.value = true
  try {
    photos.value = await renderModelPhotos(props.stlUrl, modelColor.value, background.value)
  } catch {
    toast.show('No se pudieron crear las fotos. Vuelve a generar el modelo e intenta de nuevo.', 'error')
  } finally {
    rendering.value = false
  }
}

function photoName(p: ModelPhoto): string {
  return `${fileBaseName(new Date(), 'Tonko', `${name.value || 'Modelo'} ${p.slug}`)}.jpg`
}

function downloadAll() {
  for (const p of photos.value) {
    const a = document.createElement('a')
    a.href = p.dataUrl
    a.download = photoName(p)
    a.click()
  }
}

const sizeText = computed(() => (props.heightMm ? `${(props.heightMm / 10).toFixed(props.heightMm % 10 ? 1 : 0)} cm de alto` : ''))
const priceText = computed(() => (price.value ? formatMXN(price.value).replace(/\.00$/, '') : ''))
const contact = computed(() => (whatsapp.value ? `WhatsApp ${whatsapp.value}` : 'mensaje privado'))
const productName = computed(() => name.value.trim() || 'Figura impresa en 3D')

const saleText = computed(() => [
  `${productName.value}${sizeText.value ? ` (${sizeText.value})` : ''} | Impresión 3D`,
  '',
  priceText.value ? `Precio: ${priceText.value}` : 'Precio: pregunta por mensaje',
  '',
  'Pieza impresa en 3D y terminada a mano en Tuxtla Gutiérrez, Chiapas.',
  '',
  '• Material: PLA de alta calidad',
  sizeText.value ? `• Tamaño: ${sizeText.value}` : '• Tamaño: a tu medida',
  '• Colores: elige el tuyo',
  '• También lo hacemos más grande, más chico o personalizado',
  '',
  'Entregas en Tuxtla y envíos a todo México.',
  `Pedidos por ${contact.value}.`,
  '',
  'Modelo 3D generado con IA y terminado por Tonko.',
].join('\n'))

const postText = computed(() => [
  `${productName.value} ✨`,
  '',
  'Detalles que se cuidan. Lo diseñamos, lo imprimimos en 3D y lo terminamos a mano para que llegue perfecto.',
  '',
  [sizeText.value, priceText.value].filter(Boolean).join(' · '),
  `¿Lo quieres en otro color o tamaño? Escríbenos por ${contact.value}.`,
  '',
  'Modelo 3D generado con IA y terminado por Tonko.',
  '',
  '#Tonko #Impresion3D #3DPrinting #HechoEnMexico #TuxtlaGutierrez #Chiapas #RegalosPersonalizados #Coleccionables',
].filter((l, i, a) => l !== '' || a[i - 1] !== '').join('\n'))

const texts = computed(() => [
  { id: 'sale', label: 'Publicación de venta (Marketplace)', value: saleText.value },
  { id: 'post', label: 'Post (Instagram / Facebook)', value: postText.value },
])

async function copy(text: string) {
  try {
    await navigator.clipboard.writeText(text)
    toast.show('Texto copiado. Pégalo en tu publicación.', 'success')
  } catch {
    toast.show('No se pudo copiar. Selecciona el texto a mano.', 'error')
  }
}
</script>

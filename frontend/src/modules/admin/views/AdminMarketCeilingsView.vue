<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="mb-6">
      <h1 class="text-xl font-semibold text-fg">Techos de mercado</h1>
      <p class="text-line text-sm mt-0.5">
        A cuánto se vende de verdad cada producto en Tuxtla. Al cotizar, se compara con tu precio para decirte si conviene subir.
      </p>
    </div>

    <AppAlert v-if="errorMessage" :message="errorMessage" variant="error" class="mb-4" />

    <div class="grid grid-cols-1 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] gap-6">
      <section aria-labelledby="ceilings-list-title">
        <h2 id="ceilings-list-title" class="sr-only">Techos registrados</h2>
        <div v-if="loading" class="space-y-2">
          <div v-for="i in 3" :key="i" class="h-16 bg-surface rounded-xl animate-pulse" />
        </div>
        <p v-else-if="!ceilings.length" class="text-line text-sm bg-surface rounded-xl p-6 text-center">
          Aún no hay techos. Registra el primero con 5–10 publicaciones de Marketplace de un producto parecido.
        </p>
        <ul v-else class="space-y-2">
          <li v-for="c in ceilings" :key="c.id" class="bg-surface border border-line/20 rounded-xl px-4 py-3 flex flex-wrap items-center gap-x-4 gap-y-1">
            <div class="flex-1 min-w-48">
              <p class="flex flex-wrap items-center gap-2 text-fg text-sm font-medium">
                {{ c.name }}
                <span v-if="c.origin === 'B'" class="text-xs px-1.5 py-0.5 rounded bg-warning/15 text-warning">Por actualizar</span>
                <span v-if="c.licensed" class="text-xs px-1.5 py-0.5 rounded bg-danger/15 text-danger">Licencia</span>
              </p>
              <p class="text-line/70 text-xs">{{ c.observed_on }}<span v-if="c.source"> · {{ c.source }}</span></p>
              <p v-if="c.notes" class="text-line/70 text-xs">{{ c.notes }}</p>
            </div>
            <p class="text-fg font-semibold">{{ formatMXN(c.price_per_piece) }}<span class="text-line/70 text-xs font-normal">/pieza</span></p>
            <div class="flex gap-1">
              <button type="button" class="px-2 py-1 text-xs rounded bg-line/10 text-line hover:bg-line/20" @click="edit(c)">Editar</button>
              <button type="button" class="px-2 py-1 text-xs rounded bg-red-100 text-red-700 hover:bg-red-200" :aria-label="`Eliminar techo de ${c.name}`" @click="remove(c)">Eliminar</button>
            </div>
          </li>
        </ul>
      </section>

      <section class="bg-surface border border-line/20 rounded-xl p-4 self-start" aria-labelledby="ceiling-form-title">
        <h2 id="ceiling-form-title" class="text-sm font-semibold text-fg mb-3">{{ editingId ? 'Editar techo' : 'Registrar techo' }}</h2>
        <div class="space-y-3">
          <div>
            <label for="ceiling-name" class="block text-xs text-line mb-1">Producto</label>
            <input id="ceiling-name" v-model="form.name" :class="inputCls" placeholder="Ej: Llavero Pokémon 4 cm, un color" />
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label for="ceiling-price" class="flex items-center gap-1 text-xs text-line mb-1">
                Techo por pieza
                <InfoTooltip text="La mediana de 5–10 precios de un producto equivalente (mismo tamaño ±20 %, mismos colores y acabado), con IVA. Si solo hay precios de Mercado Libre, réstales ~20 %." />
              </label>
              <input id="ceiling-price" v-model="form.price_per_piece" type="number" min="0" step="0.5" :class="inputCls" />
            </div>
            <div>
              <label for="ceiling-date" class="block text-xs text-line mb-1">Fecha en que lo revisaste</label>
              <input id="ceiling-date" v-model="form.observed_on" type="date" :class="inputCls" />
            </div>
          </div>
          <div>
            <label for="ceiling-source" class="block text-xs text-line mb-1">Fuente</label>
            <input id="ceiling-source" v-model="form.source" :class="inputCls" placeholder="Ej: 7 publicaciones de Marketplace Tuxtla" />
          </div>
          <div>
            <label for="ceiling-notes" class="block text-xs text-line mb-1">Notas</label>
            <textarea id="ceiling-notes" v-model="form.notes" rows="2" :class="inputCls" />
          </div>
          <label class="inline-flex items-center gap-2 text-sm text-line">
            <input v-model="form.licensed" type="checkbox" class="accent-brand" />
            Personaje con licencia (solo se vende por pedido directo)
          </label>
          <p v-if="formError" class="text-danger text-xs">{{ formError }}</p>
          <div class="flex gap-2">
            <AppButton v-if="editingId" variant="ghost" class="flex-1" @click="reset">Cancelar</AppButton>
            <AppButton class="flex-1" :loading="saving" @click="save">{{ editingId ? 'Guardar' : 'Registrar' }}</AppButton>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import api from '@/services/api'
import AppAlert from '@/components/ui/AppAlert.vue'
import AppButton from '@/components/ui/AppButton.vue'
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { useToast } from '@/composables/useToast'
import { extractErrorMessage } from '@/utils/errors'
import { formatMXN, trimDecimal } from '@/utils/formatters'

interface Ceiling { id: string; name: string; price_per_piece: string; licensed: boolean; source: string; observed_on: string; notes: string; origin: 'A' | 'B' }

const toast = useToast()
const inputCls = 'w-full bg-ink border border-line/30 rounded-lg px-3 py-2 text-sm text-fg'
const today = () => new Date().toLocaleDateString('en-CA') // AAAA-MM-DD en la zona del equipo
const blank = () => ({ name: '', price_per_piece: '', observed_on: today(), source: '', notes: '', licensed: false })

const ceilings = ref<Ceiling[]>([])
const loading = ref(true)
const errorMessage = ref('')
const form = ref(blank())
const editingId = ref<string | null>(null)
const saving = ref(false)
const formError = ref('')

async function load() {
  try {
    ceilings.value = (await api.get('/admin/catalog/ceilings/')).data.data
  } catch (err) {
    errorMessage.value = extractErrorMessage(err, 'No se pudieron cargar los techos.')
  } finally {
    loading.value = false
  }
}

function reset() {
  form.value = blank()
  editingId.value = null
  formError.value = ''
}

function edit(c: Ceiling) {
  form.value = { name: c.name, price_per_piece: trimDecimal(c.price_per_piece), observed_on: c.observed_on, source: c.source, notes: c.notes, licensed: c.licensed }
  editingId.value = c.id
  formError.value = ''
}

async function save() {
  if (saving.value) return
  if (!form.value.name.trim()) { formError.value = 'Escribe el producto.'; return }
  if (!(Number(form.value.price_per_piece) > 0)) { formError.value = 'El techo por pieza debe ser mayor a $0.'; return }
  if (!form.value.observed_on) { formError.value = 'Pon la fecha en que revisaste los precios.'; return }
  saving.value = true
  formError.value = ''
  const payload = { ...form.value, price_per_piece: Number(form.value.price_per_piece).toFixed(2) }
  try {
    if (editingId.value) await api.put(`/admin/catalog/ceilings/${editingId.value}/`, payload)
    else await api.post('/admin/catalog/ceilings/', payload)
    toast.show(editingId.value ? 'Techo actualizado.' : 'Techo registrado.', 'success')
    reset()
    await load()
  } catch (err) {
    formError.value = extractErrorMessage(err, 'No se pudo guardar el techo.')
  } finally {
    saving.value = false
  }
}

async function remove(c: Ceiling) {
  if (!confirm(`¿Eliminar el techo de "${c.name}"?`)) return
  try {
    await api.delete(`/admin/catalog/ceilings/${c.id}/`)
    if (editingId.value === c.id) reset()
    await load()
  } catch (err) {
    toast.show(extractErrorMessage(err, 'No se pudo eliminar el techo.'), 'error')
  }
}

onMounted(load)
</script>

<template>
  <section class="bg-surface rounded-xl p-4 sm:p-5" aria-labelledby="parts-title">
    <h2 id="parts-title" class="text-sm font-semibold text-fg mb-1">Dividir en partes</h2>
    <p class="text-line/70 text-xs mb-4">
      Corta el modelo en partes con pernos en D (solo entran en una posición, 0.2 mm de holgura). Sirve para imprimir cada parte en su color,
      con menos soportes y mejor acabado. Las alturas se miden desde la base.
    </p>

    <div class="flex flex-wrap gap-2 mb-4" role="radiogroup" aria-label="Forma de dividir">
      <button
        v-for="opt in modes" :key="opt.value" type="button" role="radio" :aria-checked="mode === opt.value"
        class="px-3 py-1.5 rounded-lg text-sm border transition-colors"
        :class="mode === opt.value ? 'border-brand text-brand' : 'border-line/30 text-line hover:border-line/60'"
        @click="mode = opt.value; suggested = false"
      >{{ opt.label }}</button>
    </div>

    <template v-if="mode === 'humanoid'">
      <p class="text-line/70 text-xs mb-3">
        Separa cabeza, torso, brazos, manos, piernas y pies: cada parte se imprime sola, en su mejor orientación, para un acabado tipo resina.
        Manos y pies se cortan solo si hay muñeca o tobillo claro y el perno sale de al menos 2 mm. Usa "Detectar cuerpo" y ajusta si hace falta.
      </p>
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3 items-end">
        <div>
          <label for="hum-neck" class="block text-xs text-line mb-1">Cuello (mm desde la base)</label>
          <input id="hum-neck" v-model.number="body.neck" type="number" min="1" step="0.5" :class="inputCls" />
        </div>
        <div>
          <label for="hum-hip" class="block text-xs text-line mb-1">Cadera (mm desde la base)</label>
          <input id="hum-hip" v-model.number="body.hip" type="number" min="1" step="0.5" :class="inputCls" />
        </div>
        <div>
          <label for="hum-shoulder" class="block text-xs text-line mb-1">Hombros (mm del centro a cada lado)</label>
          <input id="hum-shoulder" v-model.number="body.shoulder" type="number" min="1" step="0.5" :class="inputCls" />
        </div>
        <label class="flex items-center gap-2 text-sm text-fg py-2">
          <input v-model="body.split_legs" type="checkbox" class="accent-brand" /> Piernas separadas
        </label>
      </div>
    </template>

    <div v-else class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3 items-end">
      <div>
        <label for="parts-count" class="block text-xs text-line mb-1">Número de partes</label>
        <select id="parts-count" v-model.number="count" :class="inputCls" @change="resizeCuts">
          <option v-for="n in [2, 3, 4, 5, 6]" :key="n" :value="n">{{ n }} partes</option>
        </select>
      </div>
      <div class="sm:col-span-1 xl:col-span-3 flex flex-wrap gap-2">
        <button
          type="button"
          class="px-4 py-2 rounded-lg border border-line/40 text-fg text-sm font-medium hover:border-brand transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          :disabled="busy"
          :title="busy ? 'Espera a que termine' : ''"
          @click="suggest"
        >Sugerir cortes</button>
      </div>
    </div>

    <button
      v-if="mode === 'humanoid'" type="button"
      class="mt-3 px-4 py-2 rounded-lg border border-line/40 text-fg text-sm font-medium hover:border-brand transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
      :disabled="busy" :title="busy ? 'Espera a que termine' : ''" @click="suggest"
    >Detectar cuerpo</button>
    <p v-if="mode === 'humanoid' && suggested" class="text-line/70 text-xs mt-2">
      Si los brazos van pegados al cuerpo no salen como pieza aparte; baja "Hombros" para cortarlos más adentro.
    </p>

    <div v-if="mode === 'heights'" class="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-5 gap-3 mt-4">
      <div v-for="(_, i) in cuts" :key="i">
        <label :for="`cut-${i}`" class="block text-xs text-line mb-1">Corte {{ i + 1 }} (mm)</label>
        <input :id="`cut-${i}`" v-model.number="cuts[i]" type="number" min="1" :max="heightMm - 1" step="0.5" :class="inputCls" />
      </div>
    </div>
    <p v-if="mode === 'heights' && suggested" class="text-line/70 text-xs mt-2">
      Sugeridos en las partes más angostas del modelo. Ajústalos si quieres que el corte caiga en otro lado (cuello, cintura, borde de un gorro).
    </p>

    <div class="flex flex-wrap items-center gap-2 mt-4">
      <span :title="disabledReason">
        <button
          type="button"
          class="px-4 py-2 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          :disabled="!!disabledReason"
          @click="split"
        >{{ busy ? 'Dividiendo…' : 'Crear partes (.zip)' }}</button>
      </span>
      <p v-if="error" class="text-danger text-sm" role="alert">{{ error }}</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useToast } from '@/composables/useToast'

const props = defineProps<{ stlUrl: string; heightMm: number; baseName: string }>()
const toast = useToast()
const inputCls = 'w-full bg-ink border border-line/30 rounded-lg px-3 py-2 text-sm text-fg'

const modes = [{ value: 'heights', label: 'Por alturas' }, { value: 'humanoid', label: 'Cuerpo humano' }] as const
const mode = ref<'heights' | 'humanoid'>('heights')
const body = ref<{ neck: number | ''; hip: number | ''; shoulder: number | ''; split_legs: boolean }>({ neck: '', hip: '', shoulder: '', split_legs: true })
const count = ref(3)
const cuts = ref<(number | '')[]>(['', ''])
const busy = ref(false)
const suggested = ref(false)
const error = ref('')

watch(() => props.stlUrl, () => {
  cuts.value = Array(count.value - 1).fill('')
  body.value = { neck: '', hip: '', shoulder: '', split_legs: true }
  suggested.value = false
})

function resizeCuts() {
  cuts.value = Array.from({ length: count.value - 1 }, (_, i) => cuts.value[i] ?? '')
  suggested.value = false
}

const disabledReason = computed(() => {
  if (busy.value) return 'Dividiendo, espera…'
  if (mode.value === 'humanoid') {
    const { neck, hip, shoulder } = body.value
    if (neck === '' || hip === '' || shoulder === '') return 'Llena cuello, cadera y hombros, o usa "Detectar cuerpo"'
    if (!(hip > 1 && hip < neck && neck < props.heightMm - 1)) return 'La cadera debe quedar abajo del cuello, y los dos dentro de la altura del modelo'
    if (shoulder <= 0) return 'Hombros debe ser mayor a 0'
    return ''
  }
  if (cuts.value.some((c) => c === '' || c <= 1 || c >= props.heightMm - 1)) return `Escribe cada corte entre 1 y ${Math.floor(props.heightMm - 1)} mm, o usa "Sugerir cortes"`
  if (new Set(cuts.value).size !== cuts.value.length) return 'Dos cortes no pueden quedar a la misma altura'
  return ''
})

async function stlBase64(): Promise<string> {
  const buf = await (await fetch(props.stlUrl)).arrayBuffer()
  let bin = ''
  const bytes = new Uint8Array(buf)
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
  return btoa(bin)
}

async function post(path: string, body: object): Promise<Response> {
  const res = await fetch(`/hunyuan/${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  if (res.status === 502 || res.status === 504) throw new Error('El generador no está encendido. Arráncalo con tools\\hunyuan3d\\start.bat en print-automation.')
  if (!res.ok) {
    const data = await res.json().catch(() => null)
    throw new Error(data?.text ?? 'No se pudo dividir el modelo. Prueba con otras alturas de corte.')
  }
  return res
}

async function suggest() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    const data = await (await post('suggest_cuts', { stl: await stlBase64(), parts: count.value, mode: mode.value })).json()
    if (mode.value === 'humanoid') {
      body.value = data.humanoid
      suggested.value = true
      return
    }
    const found: number[] = data.cuts
    cuts.value = Array.from({ length: count.value - 1 }, (_, i) => found[i] ?? '')
    suggested.value = true
    if (found.length < count.value - 1) toast.show('No encontré tantas partes angostas; completa los cortes que faltan a mano.', 'info')
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'No se pudieron sugerir cortes.'
  } finally {
    busy.value = false
  }
}

async function split() {
  if (disabledReason.value) return
  busy.value = true
  error.value = ''
  try {
    const name = props.baseName || 'modelo'
    const payload = mode.value === 'humanoid' ? { mode: 'humanoid', humanoid: body.value } : { cuts: cuts.value }
    const blob = await (await post('split', { stl: await stlBase64(), name, ...payload })).blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${name}_partes.zip`
    a.click()
    URL.revokeObjectURL(url)
    toast.show(mode.value === 'humanoid' ? 'Listo: las partes del cuerpo van en el .zip, cada una con su nombre.' : `Listo: ${cuts.value.length + 1} partes en el .zip, de abajo hacia arriba.`, 'success')
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'No se pudo dividir el modelo.'
  } finally {
    busy.value = false
  }
}
</script>

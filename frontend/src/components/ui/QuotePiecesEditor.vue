<template>
  <div class="mt-4 p-3 rounded-lg border border-line/20">
    <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
      <div class="flex items-center gap-1.5">
        <span class="text-sm font-medium text-line">Piezas</span>
        <InfoTooltip text="Lee uno o varios .gcode.3mf; desmarca las placas que no entren en la cotización. Si te piden un archivo varias veces, súbele las copias y se suma peso, tiempo y piezas. Cada pieza sale como su renglón en el PDF; el precio se calcula con el peso y tiempo totales." />
      </div>
      <label
        :class="[
          'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border border-line/20 cursor-pointer hover:text-fg',
          parsing ? 'opacity-60 pointer-events-none' : 'text-line',
        ]"
      >
        <IconDocumentText class="w-4 h-4" />
        {{ parsing ? 'Leyendo…' : files.length ? 'Agregar otro .gcode.3mf' : 'Leer .gcode.3mf' }}
        <input type="file" accept=".3mf" class="sr-only" aria-label="Archivo laminado de Bambu Studio (.gcode.3mf)" @change="handleFile" />
      </label>
    </div>

    <p v-if="!files.length" class="text-xs text-line/70 mb-2">
      ¿Va en varios colores? Lamínalo en Bambu Studio y lee aquí el archivo: a mano no se puede calcular cuánto filamento y tiempo se van en la purga del AMS.
    </p>

    <p v-if="parseError" class="text-xs text-danger mb-2">{{ parseError }}</p>

    <!-- Archivos leídos: cada uno con cuántas veces se imprime -->
    <div v-for="(file, f) in files" :key="file.key" class="grid grid-cols-[minmax(0,1fr)_5rem_auto] gap-2 items-center mb-1.5 text-xs">
      <div class="min-w-0">
        <p class="text-fg truncate" :title="file.name">{{ file.name }}</p>
        <p class="text-line/70">{{ selectedPlates(file).length }} de {{ file.plates.length }} placa{{ file.plates.length === 1 ? '' : 's' }} · {{ formatGrams(fileGrams(file)) }} · {{ formatHours(fileHours(file)) }} por copia</p>
      </div>
      <label class="text-line/70">
        <span class="sr-only">Copias de {{ file.name }}</span>
        <span aria-hidden="true" class="inline-flex items-center gap-1">Copias
          <InfoTooltip text="Cuántas veces vas a imprimir este archivo completo. Si te piden 2, pon 2: se duplican gramos, tiempo y piezas." />
        </span>
        <input
          v-model.number="file.copies"
          type="number"
          min="1"
          class="w-full rounded-lg bg-surface border border-line/20 text-fg px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-brand"
          @change="recompute"
        />
      </label>
      <button type="button" class="h-8 px-2 text-line hover:text-danger" :aria-label="`Quitar el archivo ${file.name}`" @click="removeFile(f)">✕</button>
      <!-- Placas a cotizar: si el cliente solo quiere algunas, desmarca las demás -->
      <fieldset v-if="file.plates.length > 1" class="col-span-3 flex flex-wrap gap-1.5 mb-1">
        <legend class="sr-only">Placas de {{ file.name }} que entran en la cotización</legend>
        <label
          v-for="pl in file.plates"
          :key="pl.plate"
          :class="[
            'inline-flex items-center gap-1.5 px-2 py-1 rounded-lg border cursor-pointer',
            pl.selected ? 'border-brand/60 text-fg' : 'border-line/20 text-line/70 line-through',
          ]"
          :title="pl.object_names.join(', ')"
        >
          <input v-model="pl.selected" type="checkbox" class="accent-brand" @change="recompute" />
          Placa {{ pl.plate }} · {{ formatGrams(Number(pl.grams_total)) }}
        </label>
      </fieldset>
    </div>

    <template v-if="summary">
      <p class="text-xs text-line/70">{{ summary }}</p>
      <!-- Plan por día: solo cuando el trabajo no cabe en un día de impresora -->
      <div v-if="platePlan.length > 1" class="text-xs mt-2 mb-1">
        <p class="inline-flex items-center gap-1 text-fg font-medium">
          Plan de impresión: {{ platePlan.length }} días
          <InfoTooltip :text="`Placas en el orden del archivo, en días de hasta ${PRINT_HOURS_PER_DAY} h de impresora (lo que rinde un día real según tu historial de Bambu Studio). Una placa no se parte: si no cabe, pasa al día siguiente. La fecha de entrega ya suma fallas e imprevistos.`" />
        </p>
        <ol class="mt-1 space-y-0.5 text-line/70">
          <li v-for="(day, d) in platePlan" :key="d">
            <span class="text-fg">Día {{ d + 1 }}</span> · {{ formatHours(day.hours) }}: {{ describeDay(day.plates) }}
          </li>
        </ol>
      </div>
      <p class="flex flex-wrap items-center gap-1.5 text-xs text-line/70 mt-1 mb-2">
        <span
          v-for="color in colors"
          :key="color"
          class="w-3.5 h-3.5 rounded-full border border-line/40"
          :style="{ backgroundColor: color }"
          :title="color"
        />
        <span v-if="colors.length > 1">Sale en {{ colors.length }} colores con el AMS: no hace falta pintar. El peso y el tiempo ya incluyen la purga y los cambios de color.</span>
        <span v-else-if="colors.length === 1">Un solo color: si la pieza debe llevar más colores, toca pintarla.</span>
      </p>
    </template>

    <!-- En celular: nombre en su propio renglón y debajo cantidad, gramos y quitar -->
    <div v-for="(item, i) in modelValue" :key="i" class="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto] sm:grid-cols-[minmax(0,1fr)_4.5rem_7rem_auto] gap-1.5 mb-3 sm:mb-1.5 items-end">
      <AppInput class="col-span-3 sm:col-span-1" :model-value="item.name" :label="i === 0 ? 'Nombre' : ''" :tooltip="i === 0 ? 'Cómo se llama la pieza en el PDF del cliente (un renglón por pieza).' : undefined" :aria-label="`Nombre de la pieza ${i + 1}`" placeholder="Charola 25 cm" @update:model-value="update(i, 'name', $event)" />
      <AppInput :model-value="item.quantity" :label="i === 0 ? 'Cant.' : ''" :tooltip="i === 0 ? 'Cuántas piezas de esta van en el pedido. Si viene de un .gcode.3mf, el peso y el tiempo se multiplican por esta cantidad.' : undefined" :aria-label="`Cantidad de la pieza ${i + 1}`" type="number" placeholder="1" @update:model-value="update(i, 'quantity', $event)" />
      <AppInput :model-value="item.grams" :label="i === 0 ? 'Gramos c/u' : ''" :tooltip="i === 0 ? 'Cuánto pesa una pieza. Si la pieza viene de un .gcode.3mf, cantidad × gramos se suma al peso total y cambia el precio; también reparte el total del PDF entre las piezas.' : undefined" :aria-label="`Gramos por pieza ${i + 1}`" type="number" placeholder="—" @update:model-value="update(i, 'grams', $event)" />
      <button
        type="button"
        class="h-9 px-2 text-line hover:text-danger"
        :aria-label="`Quitar la pieza ${i + 1}`"
        @click="removePiece(i)"
      >✕</button>
    </div>

    <button
      type="button"
      class="text-xs font-medium text-brand hover:text-brand/80"
      @click="emit('update:modelValue', [...modelValue, { name: '', quantity: '1', grams: '' }])"
    >+ Agregar pieza</button>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { PRINT_HOURS_PER_DAY, planPlatesByDay } from '@/utils/pricingRules'
import { SUPPORT_MINUTES_PER_PIECE } from '@/components/ui/FinishLevelPicker.vue'
import api from '@/services/api'
import AppInput from '@/components/ui/AppInput.vue'
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { IconDocumentText } from '@/components/ui/icons'
import { extractErrorMessage } from '@/utils/errors'

export interface PieceDraft {
  name: string
  quantity: string
  grams: string
  /** Horas por pieza (promedio de su placa, con su parte de purga). Solo existe si vino de un .gcode.3mf; no se manda al backend. */
  hours?: number
}

interface ReadFile {
  key: number
  name: string
  plates: Plate[]
  copies: number
}

interface Plate {
  plate: number
  object_names: string[]
  colors?: string[]
  /** La placa lleva soportes (Bambu: support_used). */
  has_supports?: boolean
  grams_total: string
  hours_total: string
  grams_per_piece: string
  hours_per_piece: string
  /** Si entra en la cotización (casilla por placa). */
  selected: boolean
}

const props = defineProps<{ modelValue: PieceDraft[] }>()
const emit = defineEmits<{
  'update:modelValue': [value: PieceDraft[]]
  /** Peso, horas y colores de todas las placas del archivo, para llenar el formulario. */
  filled: [value: { grams: number; hours: number; colors: string[]; supports: boolean; supportPieces: number }]
}>()

const parsing = ref(false)
const parseError = ref('')
const summary = ref('')
const colors = ref<string[]>([])
const files = ref<ReadFile[]>([])
let nextKey = 0

function formatGrams(grams: number): string {
  return `${grams.toFixed(2)} g`
}

const selectedPlates = (file: ReadFile) => file.plates.filter((pl) => pl.selected)
const fileGrams = (file: ReadFile) => selectedPlates(file).reduce((sum, pl) => sum + Number(pl.grams_total), 0)
const fileHours = (file: ReadFile) => selectedPlates(file).reduce((sum, pl) => sum + Number(pl.hours_total), 0)

// Cada copia de cada placa marcada, en orden, repartida en días de impresora.
interface PlannedPlate { file: string; copy: number; plate: number; hours: number }
const platePlan = computed(() =>
  planPlatesByDay<PlannedPlate>(
    files.value.flatMap((file) =>
      Array.from({ length: Math.max(1, Math.round(Number(file.copies) || 1)) }, (_, c) =>
        selectedPlates(file).map((pl) => ({
          file: file.name.replace(/\.gcode\.3mf$/i, ''),
          copy: c + 1,
          plate: pl.plate,
          hours: Number(pl.hours_total),
        })),
      ).flat(),
    ),
  ),
)

// "copia 1: placas 1, 2, 3 · copia 2: placas 1, 2" (agrupa las placas seguidas del mismo archivo y copia).
function describeDay(plates: PlannedPlate[]): string {
  const groups: { key: string; label: string; plates: number[] }[] = []
  const many = files.value.length > 1
  for (const pl of plates) {
    const key = `${pl.file}|${pl.copy}`
    const last = groups[groups.length - 1]
    if (last?.key === key) last.plates.push(pl.plate)
    else {
      const copies = files.value.find((f) => f.name.replace(/\.gcode\.3mf$/i, '') === pl.file)?.copies ?? 1
      const label = [many ? pl.file : '', copies > 1 ? `copia ${pl.copy}` : ''].filter(Boolean).join(' ')
      groups.push({ key, label, plates: [pl.plate] })
    }
  }
  return groups
    .map((g) => `${g.label ? `${g.label}: ` : ''}placa${g.plates.length > 1 ? 's' : ''} ${g.plates.join(', ')}`)
    .join(' · ')
}
const hasSupports = () => files.value.some((file) => selectedPlates(file).some((pl) => pl.has_supports))
// Piezas que salen de placas con soportes (× copias del archivo): cada una hay que limpiarla.
const supportPieces = () =>
  files.value.reduce(
    (sum, file) => sum + file.copies * selectedPlates(file).filter((pl) => pl.has_supports).reduce((n, pl) => n + pl.object_names.length, 0),
    0,
  )

function supportsNote(): string {
  const plates = files.value.flatMap((file) => selectedPlates(file).filter((pl) => pl.has_supports).map((pl) => pl.plate))
  return plates.length ? ` Lleva soportes (placa ${plates.join(', ')}): subí el acabado a Básico y sugerí ${SUPPORT_MINUTES_PER_PIECE} min por pieza (${supportPieces()} piezas) para quitarlos.` : ''
}

function formatHours(hours: number): string {
  const h = Math.floor(hours)
  return `${h} h ${Math.round((hours - h) * 60)} min`
}

// Suma todos los archivos × sus copias: llena peso y tiempo y arma la lista de piezas.
// Piezas con el mismo nombre se juntan; los gramos por pieza son el promedio de su placa
// (Bambu solo reporta el peso por placa).
function recompute() {
  for (const file of files.value) file.copies = Math.max(1, Math.round(Number(file.copies) || 1))
  if (!files.value.some((file) => selectedPlates(file).length)) {
    summary.value = files.value.length ? 'Ninguna placa marcada: marca al menos una para cotizar.' : ''
    colors.value = []
    emit('update:modelValue', [])
    if (files.value.length) emit('filled', { grams: 0, hours: 0, colors: [], supports: false, supportPieces: 0 })
    return
  }
  const byName = new Map<string, PieceDraft>()
  let grams = 0
  let hours = 0
  for (const file of files.value) {
    grams += fileGrams(file) * file.copies
    hours += fileHours(file) * file.copies
    for (const pl of selectedPlates(file)) {
      for (const raw of pl.object_names) {
        // Quita la extensión aunque Bambu le agregue sufijo ("base.stl_A" → "base_A").
        const name = raw.replace(/\.(stl|3mf|obj|step)(?=_|$)/gi, '')
        const found = byName.get(name)
        if (found) found.quantity = String(Number(found.quantity) + file.copies)
        else byName.set(name, { name, quantity: String(file.copies), grams: String(Number(pl.grams_per_piece)), hours: Number(pl.hours_per_piece) })
      }
    }
  }
  emit('update:modelValue', [...byName.values()])
  colors.value = [...new Set(files.value.flatMap((file) => selectedPlates(file).flatMap((pl) => pl.colors ?? [])))]
  emit('filled', { grams, hours, colors: colors.value, supports: hasSupports(), supportPieces: supportPieces() })
  summary.value = `Total: ${formatGrams(grams)} · ${formatHours(hours)}. Ya llené peso y tiempo.${supportsNote()}`
}

function removePiece(index: number) {
  const items = props.modelValue.filter((_, j) => j !== index)
  emit('update:modelValue', items)
  refillFromPieces(items)
}

function removeFile(index: number) {
  files.value.splice(index, 1)
  recompute()
}

function update(index: number, field: keyof PieceDraft, value: string) {
  const items = props.modelValue.map((item, i) => (i === index ? { ...item, [field]: value } : item))
  emit('update:modelValue', items)
  if (field !== 'name') refillFromPieces(items)
}

// Si cambias la cantidad o los gramos de una pieza leída del archivo, el peso y el tiempo
// se vuelven a sumar pieza por pieza: 3 Pikachus pesan y tardan 3 veces lo de uno.
function refillFromPieces(items: PieceDraft[]) {
  if (!items.length || items.some((item) => item.hours === undefined)) {
    // Hay piezas agregadas a mano (sin tiempo conocido): el peso y el tiempo se capturan abajo a mano.
    if (files.value.length) summary.value = 'Agregaste piezas a mano: revisa que el peso y el tiempo de abajo incluyan todo.'
    return
  }
  let grams = 0
  let hours = 0
  for (const item of items) {
    const quantity = Math.max(0, Math.round(Number(item.quantity) || 0))
    grams += quantity * (Number(item.grams) || 0)
    hours += quantity * (item.hours ?? 0)
  }
  emit('filled', { grams, hours, colors: colors.value, supports: hasSupports(), supportPieces: supportPieces() })
  summary.value = `Total: ${formatGrams(grams)} · ${formatHours(hours)} (suma de cada pieza × su cantidad). Ya llené peso y tiempo.`
}

async function handleFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = '' // permite volver a elegir el mismo archivo
  if (!file) return
  parsing.value = true
  parseError.value = ''
  try {
    const body = new FormData()
    body.append('file', file)
    const { data } = await api.post('/admin/calculator/parse-3mf/', body, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    const plates: Plate[] = data.data.plates.map((pl: Omit<Plate, 'selected'>) => ({ ...pl, selected: true }))
    files.value.push({ key: nextKey++, name: file.name, plates, copies: 1 })
    recompute()
  } catch (err: any) {
    parseError.value = extractErrorMessage(err, 'No se pudo leer el archivo')
  } finally {
    parsing.value = false
  }
}
</script>

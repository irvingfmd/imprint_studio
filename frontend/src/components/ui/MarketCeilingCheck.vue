<template>
  <section class="mt-3 rounded-lg border border-line/20 p-3 text-xs" aria-labelledby="ceiling-title">
    <p id="ceiling-title" class="flex items-center gap-1 text-line mb-2">
      Techo de mercado
      <InfoTooltip text="A cuánto se vende de verdad algo parecido en Tuxtla (docs/business/07-market-ceiling.md). Se compara con el total con IVA, que es lo que ve el cliente. Los techos se registran en Catálogo → Techos de mercado." />
    </p>

    <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
      <select v-model="choice" aria-label="Techo de mercado a comparar" :class="inputCls">
        <option value="">Sin comparar</option>
        <optgroup v-if="ceilings.length" label="Registrados">
          <option v-for="c in ceilings" :key="c.id" :value="`reg:${c.id}`">{{ c.name }} · {{ formatMXN(c.price_per_piece) }}/pieza</option>
        </optgroup>
        <optgroup label="Por categoría (estimado)">
          <option v-for="c in CATEGORY_CEILINGS" :key="c.key" :value="`cat:${c.key}`">{{ c.label }} · {{ formatMXN(c.low) }}</option>
        </optgroup>
        <option value="manual">Escribir el techo</option>
      </select>
      <div v-if="choice" class="flex items-center gap-2 text-line/70">
        <template v-if="choice === 'manual'">
          <label for="ceiling-manual" class="sr-only">Techo por pieza</label>
          <input id="ceiling-manual" v-model="manualPrice" type="number" min="0" step="0.5" placeholder="Techo por pieza ($)" class="w-full bg-ink border border-line/30 rounded-lg px-2 py-1.5 text-sm text-fg" />
        </template>
        <label for="ceiling-pieces" class="shrink-0">Piezas</label>
        <input id="ceiling-pieces" v-model.number="piecesInput" type="number" min="1" class="w-20 bg-ink border border-line/30 rounded-lg px-2 py-1 text-sm text-fg" />
      </div>
    </div>

    <div v-if="choice.startsWith('cat:')" class="flex flex-wrap gap-x-4 gap-y-1 mt-2 text-line">
      <label class="inline-flex items-center gap-1"><input v-model="seasonal" type="checkbox" class="accent-brand" /> De temporada (+20 %)</label>
      <label class="inline-flex items-center gap-1"><input v-model="custom" type="checkbox" class="accent-brand" /> Personalizado (+30 %)</label>
    </div>

    <template v-if="result">
      <p class="mt-2 text-fg">
        Techo: {{ formatMXN(perPiece!) }} × {{ pieces }} = <strong>{{ formatMXN(ceilingTotal) }}</strong>
        <span class="text-line/70"> · costo × 3 con IVA: {{ formatMXN(result.cost3) }}</span>
      </p>
      <p class="flex flex-wrap gap-1.5 mt-1">
        <span v-if="origin === 'B'" class="px-1.5 py-0.5 rounded bg-warning/15 text-warning">POR ACTUALIZAR · más de 3 meses</span>
        <span v-if="origin === 'D'" class="px-1.5 py-0.5 rounded bg-warning/15 text-warning">ESTIMADO, SIN VALIDAR</span>
        <span v-if="licensed" class="px-1.5 py-0.5 rounded bg-danger/15 text-danger">Licencia: solo por pedido directo</span>
        <span class="text-line/70">Origen {{ origin }}<span v-if="observedOn"> · {{ observedOn }}</span></span>
      </p>
      <p :class="['mt-1', result.decisionCase === 3 ? 'text-danger' : 'text-success']">
        Caso {{ result.decisionCase }}: {{ CASE_TEXT[result.decisionCase] }}
      </p>
      <button
        v-if="result.decisionCase !== 3 && result.marginToCeiling !== null"
        type="button"
        class="mt-2 px-2 py-1 rounded bg-brand text-accent-ink hover:bg-brand/90"
        @click="emit('use-margin', String(result.marginToCeiling))"
      >Cobrar al techo (margen {{ result.marginToCeiling }}%)</button>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import api from '@/services/api'
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { formatMXN } from '@/utils/formatters'
import { CATEGORY_CEILINGS, CUSTOM_CEILING_BONUS, SEASON_CEILING_BONUS, evaluateCeiling } from '@/utils/pricingRules'

interface Ceiling { id: string; name: string; price_per_piece: string; licensed: boolean; observed_on: string; origin: 'A' | 'B' }

// cost = subtotal de la cotización (costo total sin margen ni IVA); pieces = piezas del trabajo.
const props = defineProps<{ cost: string | number; taxAmount: string | number; totalPrice: string | number; roundingAdjustment?: string | number; pieces: number }>()
const emit = defineEmits<{ 'use-margin': [value: string] }>()

const CASE_TEXT: Record<number, string> = {
  1: 'costo × 3 cabe bajo el techo. Vende a público cerca del techo; nunca arriba.',
  2: 'costo × 3 pasa el techo, pero el costo es menos de la mitad. Vende a público al techo; mayoreo abajo del techo.',
  3: 'el costo pasa la mitad del techo: así no es rentable. Optimiza (más piezas por placa, menos cambios de color, menos tiempo) o descártalo.',
}
const inputCls = 'w-full bg-ink border border-line/30 rounded-lg px-2 py-1.5 text-sm text-fg'

const ceilings = ref<Ceiling[]>([])
const choice = ref('')
const manualPrice = ref<number | ''>('')
const seasonal = ref(false)
const custom = ref(false)
const piecesInput = ref(props.pieces || 1)
watch(() => props.pieces, (n) => { piecesInput.value = n || 1 })
const pieces = computed(() => Math.max(1, Math.round(Number(piecesInput.value) || 1)))

const registered = computed(() => (choice.value.startsWith('reg:') ? ceilings.value.find((c) => `reg:${c.id}` === choice.value) : undefined))
const category = computed(() => (choice.value.startsWith('cat:') ? CATEGORY_CEILINGS.find((c) => `cat:${c.key}` === choice.value) : undefined))

const perPiece = computed<number | null>(() => {
  if (registered.value) return Number(registered.value.price_per_piece)
  if (category.value) return category.value.low * (1 + (seasonal.value ? SEASON_CEILING_BONUS : 0) + (custom.value ? CUSTOM_CEILING_BONUS : 0))
  if (choice.value === 'manual' && Number(manualPrice.value) > 0) return Number(manualPrice.value)
  return null
})
const origin = computed(() => (registered.value ? registered.value.origin : category.value ? 'D' : 'C'))
const observedOn = computed(() => registered.value?.observed_on ?? '')
const licensed = computed(() => registered.value?.licensed ?? false)
const ceilingTotal = computed(() => (perPiece.value ?? 0) * pieces.value)

const taxRate = computed(() => {
  const taxable = Number(props.totalPrice) - Number(props.taxAmount) - Number(props.roundingAdjustment ?? 0)
  return taxable > 0 ? Number(props.taxAmount) / taxable : 0
})
const result = computed(() => (perPiece.value ? evaluateCeiling(Number(props.cost), taxRate.value, ceilingTotal.value) : null))

onMounted(async () => {
  try {
    ceilings.value = (await api.get('/admin/catalog/ceilings/')).data.data
  } catch {
    ceilings.value = [] // ponytail: sin la lista siguen las categorías y el techo escrito a mano
  }
})
</script>

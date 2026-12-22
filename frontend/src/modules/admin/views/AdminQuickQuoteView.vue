<template>
  <div class="p-4 sm:p-6 w-full">
    <h1 class="text-xl font-semibold text-fg mb-1">Cotización rápida</h1>
    <p class="text-sm text-line/70 mb-4">
      Para alguien que solo pregunta precio (WhatsApp, en persona) — no crea un pedido ni requiere que
      se registre. Escribe nombre y teléfono a mano y descarga el PDF para reenviárselo.
    </p>

    <AppAlert v-if="errorMessage" :message="errorMessage" variant="error" class="mb-4" />

    <!-- Formulario a la izquierda, resultado fijo a la derecha: aprovecha todo el ancho -->
    <div class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
    <AppCard>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-3">
        <AppInput
          v-model="form.customer_name"
          label="Nombre del cliente"
          tooltip="A quién le cotizas. Sale en el PDF y en el nombre del archivo (por ejemplo 2026-11-22_JuanPerez_…)."
          placeholder="Juan Pérez"
          :error="formErrors.customer_name"
        />
        <AppInput
          v-model="form.customer_phone"
          label="Teléfono"
          tooltip="Su WhatsApp a 10 dígitos (el +52 se agrega solo). Sale en el PDF y sirve para el botón 'Enviar por WhatsApp'."
          placeholder="9611234567"
          :error="formErrors.customer_phone"
        />
      </div>

      <QuotePiecesEditor v-model="form.items" class="!mt-0 mb-3" @filled="fillFromSlice" />

      <div>
        <label for="adminquickquote-prioridad" class="flex items-center gap-1 text-xs text-line mb-1">
          Prioridad
          <InfoTooltip text="Qué tan rápido lo quiere. Normal: 5 a 7 días hábiles. Urgente: 2 a 3 días y cuesta más (multiplicador de Configuración). Express: 1 a 2 días y cuesta todavía más." />
        </label>
        <select id="adminquickquote-prioridad" aria-label="Prioridad"
          v-model="form.priority"
          class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg focus:outline-none focus:ring-1 focus:ring-brand"
        >
          <option value="NORMAL">Normal</option>
          <option value="URGENT">Urgente</option>
          <option value="EXPRESS">Express</option>
        </select>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-3">
        <AppInput
          v-model="form.weight_grams"
          label="Peso (gramos)"
          tooltip="¿Por qué? El peso real que reporta Bambu Studio determina cuánto material (filamento/resina) se consume — nunca lo estimes a ojo."
          type="number"
          placeholder="250"
          :error="formErrors.weight_grams"
        />
        <div>
          <label class="flex items-center gap-1 text-sm font-medium text-line mb-1.5">
            Tiempo de impresión
            <InfoTooltip text="¿Por qué? Este tiempo alimenta el costo de Energía (lo que consume la impresora). El tiempo humano (mano de obra) se captura aparte, más abajo." />
          </label>
          <div class="grid grid-cols-3 gap-1.5">
            <AppInput v-model="form.print_time_days" type="number" placeholder="0" />
            <AppInput v-model="form.print_time_hrs" type="number" placeholder="0" />
            <AppInput v-model="form.print_time_mins" type="number" placeholder="0" />
          </div>
          <div class="grid grid-cols-3 gap-1.5 text-[10px] text-line/70 text-center mt-0.5">
            <span>días</span><span>horas</span><span>min</span>
          </div>
          <p v-if="formErrors.print_time_hours" class="mt-1 text-xs text-danger">{{ formErrors.print_time_hours }}</p>
        </div>
        <AppInput
          v-model="form.shipping_cost"
          label="Costo de envío (MXN)"
          tooltip="¿Por qué? Lo que te cobra la paquetería. Se suma tal cual al total final, sin margen adicional sobre este monto."
          type="number"
          placeholder="0"
          :error="formErrors.shipping_cost"
        />
        <div>
          <label class="flex items-center gap-1 text-xs text-line mb-1">
            Impresora (opcional)
            <InfoTooltip text="¿Por qué? Cada impresora consume watts distintos. Sin impresora seleccionada, el costo de Energía es $0." />
          </label>
          <select aria-label="Impresora (opcional)"
            v-model="form.printer_id"
            class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg focus:outline-none focus:ring-1 focus:ring-brand"
          >
            <option value="">Sin impresora (energía = $0)</option>
            <option v-for="p in printers" :key="p.id" :value="p.id">
              {{ p.brand ? `${p.brand} ${p.name}` : p.name }} ({{ p.power_watts }}W)
            </option>
          </select>
        </div>
        <ClientTierPicker v-model="form.profit_margin_percentage" :tiers="clientTiers" class="col-span-full" />
      </div>

      <FinishLevelPicker v-model="form.finish_level" :color-count="sliceColorCount" class="mt-3" />

      <!-- Mano de obra manual -->
      <div class="mt-4 p-3 bg-cream/60 rounded-lg border border-line/20">
        <div class="flex items-center justify-between mb-3">
          <div class="flex items-center gap-1.5">
            <span class="text-sm font-medium text-line">Mano de obra</span>
            <InfoTooltip text="¿Por qué? Tu tiempo es valioso. Cada minuto que dedicas a preparar, limpiar y empacar debe pagarse." />
          </div>
          <span class="text-sm font-semibold text-success">{{ formatMXN(String(laborTotalCost)) }}</span>
        </div>
        <p v-if="formErrors.labor" class="text-xs text-danger mb-2">{{ formErrors.labor }}</p>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-3">
          <AppInput v-model="form.labor_hourly_rate" label="Tarifa por hora (MXN)" tooltip="Cuánto cobras por una hora de TU trabajo (no de la impresora). Viene de Configuración; puedes cambiarla solo para esta cotización." type="number" placeholder="40" :error="formErrors.labor_hourly_rate" />
          <div>
            <p class="flex items-center gap-1 text-xs text-line mb-1">
              Unidad
              <InfoTooltip text="En qué escribes el tiempo de abajo: minutos u horas. Solo cambia cómo lo capturas, no el costo." />
            </p>
            <div class="flex rounded-lg border border-line/20 overflow-hidden text-xs">
              <button
                type="button"
                :class="form.labor_unit === 'min' ? 'bg-brand text-accent-ink' : 'bg-surface text-line'"
                class="flex-1 py-2"
                @click="form.labor_unit = 'min'"
              >Min</button>
              <button
                type="button"
                :class="form.labor_unit === 'hrs' ? 'bg-brand text-accent-ink' : 'bg-surface text-line'"
                class="flex-1 py-2"
                @click="form.labor_unit = 'hrs'"
              >Hrs</button>
            </div>
          </div>
        </div>

        <div v-if="laborTaskTypes.length > 0" class="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-2">
          <AppInput
            v-for="t in laborTaskTypes"
            :key="t.id"
            v-model="form.labor_minutes[t.id]"
            :label="`${t.name} (${form.labor_unit})`"
            :tooltip="`Cuánto tiempo te lleva '${t.name}' en este trabajo. Se cobra con tu tarifa por hora. Las categorías se editan en Mano de obra.`"
            type="number"
            placeholder="0"
          />
        </div>
        <p v-else class="text-xs text-line/70 mb-2">
          No hay categorías configuradas. Agrégalas en Mano de obra (menú Catálogo).
        </p>

        <p class="text-xs text-line/70 mb-3">
          Mi tiempo: {{ laborOwnMinutes }} minutos | {{ formatMXN(String(laborOwnCost)) }}
        </p>

        <div class="border border-dashed border-green-800/60 rounded-lg p-3 mb-2">
          <p class="text-xs text-success mb-2 inline-flex items-center gap-1">
            <IconUsers class="w-3.5 h-3.5" /> Agregar trabajador extra
            <InfoTooltip text="Si alguien más te ayuda (por ejemplo a pintar o armar): su nombre, lo que cobra por hora y cuánto tiempo trabaja. Se suma a la mano de obra." />
          </p>
          <div v-for="(w, i) in form.extra_workers" :key="i" class="grid grid-cols-4 gap-2 mb-2 items-end">
            <AppInput v-model="w.name" label="" placeholder="Nombre" class="col-span-2" />
            <AppInput v-model="w.hourly_rate" label="" type="number" placeholder="$/hr" />
            <div class="flex gap-1">
              <AppInput v-model="w.minutes" label="" type="number" :placeholder="form.labor_unit" />
              <button type="button" class="text-danger hover:text-danger/80 text-xs px-1" aria-label="Quitar trabajador" @click="removeExtraWorker(i)"><IconXMark class="w-3.5 h-3.5" /></button>
            </div>
          </div>
          <AppButton size="sm" variant="secondary" class="w-full" @click="addExtraWorker">+ Agregar trabajador</AppButton>
        </div>

        <div class="flex justify-between text-sm font-medium pt-2 border-t border-line/20">
          <span class="text-line">Total: {{ laborTotalMinutes }} min</span>
          <span class="text-fg">{{ formatMXN(String(laborTotalCost)) }}</span>
        </div>
      </div>

    </AppCard>

    <!-- Resultado: se queda a la vista mientras se llena el formulario -->
    <aside aria-label="Resultado de la cotización">
    <!-- Mide lo mismo que el formulario: precio arriba, desglose y gráfica en medio, botones abajo -->
    <AppCard class="h-full flex flex-col">
      <p class="text-xs text-line">Precio al cliente</p>
      <p :class="['font-brand text-4xl font-bold text-fg mt-1 transition-opacity', calculating && 'opacity-50']">{{ preview ? formatMXN(preview.total_price) : '—' }}</p>
      <p v-if="calculating" class="text-xs text-line/70" aria-live="polite">Actualizando…</p>
      <p v-if="preview" class="text-xs text-success mt-1">
        Ganancia {{ formatMXN(preview.profit_amount) }} · margen {{ form.profit_margin_percentage }}%
      </p>
      <ProfitPerHour v-if="preview" :profit="preview.profit_amount" :hours="printTimeHours" />
      <MinOrderNotice v-if="preview" :total="preview.total_price" />
      <MarketCeilingCheck
        v-if="preview"
        :cost="preview.subtotal"
        :tax-amount="preview.tax_amount"
        :total-price="preview.total_price"
        :rounding-adjustment="preview.rounding_adjustment"
        :pieces="form.items.reduce((n, i) => n + (Number(i.quantity) || 0), 0) || 1"
        @use-margin="form.profit_margin_percentage = $event"
      />
      <p v-if="preview?.delivery_days_max" class="text-xs text-line mt-0.5">
        Entrega: {{ preview.delivery_days_min }} a {{ preview.delivery_days_max }} días hábiles tras el anticipo
      </p>

      <!-- Desglose -->
      <div v-if="preview" class="mt-4 p-3 bg-cream/60 rounded-lg text-sm space-y-1.5 border border-line/20">
        <p class="text-xs font-medium text-line mb-2">Desglose de costos:</p>
        <div class="flex justify-between text-line"><span>Material</span><span>{{ formatMXN(preview.material_cost) }}</span></div>
        <div class="flex justify-between text-line"><span>Energía</span><span>{{ formatMXN(preview.energy_cost) }}</span></div>
        <div class="flex justify-between text-line"><span>Mano de obra</span><span>{{ formatMXN(preview.labor_cost) }}</span></div>
        <div v-if="Number(preview.post_processing_cost) > 0" class="flex justify-between text-line"><span>Post-procesado</span><span>{{ formatMXN(preview.post_processing_cost) }}</span></div>
        <div v-if="Number(preview.packaging_cost) > 0" class="flex justify-between text-line"><span>Empaque</span><span>{{ formatMXN(preview.packaging_cost) }}</span></div>
        <div v-if="Number(preview.risk_cost) > 0" class="flex justify-between text-line"><span>Riesgo</span><span>{{ formatMXN(preview.risk_cost) }}</span></div>
        <div v-if="Number(preview.depreciation_cost) > 0" class="flex justify-between text-line"><span>Depreciación</span><span>{{ formatMXN(preview.depreciation_cost) }}</span></div>
        <div v-if="Number(preview.shipping_cost) > 0" class="flex justify-between text-line"><span>Envío</span><span>{{ formatMXN(preview.shipping_cost) }}</span></div>
        <div class="flex justify-between text-line pt-1 border-t border-line/20"><span>Subtotal</span><span>{{ formatMXN(preview.subtotal) }}</span></div>
        <div class="flex justify-between text-line"><span>Margen de ganancia</span><span>{{ formatMXN(preview.profit_amount) }}</span></div>
        <div v-if="Number(preview.tax_amount) > 0" class="flex justify-between text-line"><span>IVA</span><span>{{ formatMXN(preview.tax_amount) }}</span></div>
        <div v-if="Number(preview.rounding_adjustment) > 0" class="flex justify-between text-line"><span>Ajuste de precio</span><span>{{ formatMXN(preview.rounding_adjustment) }}</span></div>
        <div class="flex justify-between font-semibold text-fg pt-1 border-t border-line/30"><span>Total estimado</span><span>{{ formatMXN(preview.total_price) }}</span></div>
      </div>
      <CostDonut v-if="preview" :segments="quoteCostSegments(preview)" title="Distribución del precio" class="mt-5 flex-1 flex flex-col justify-center" />
      <!-- Antes de calcular: estado vacío centrado, no un hueco -->
      <div v-else class="flex-1 flex flex-col items-center justify-center text-center gap-3 py-10">
        <span class="w-12 h-12 rounded-full bg-brand/10 text-brand flex items-center justify-center"><IconCurrencyDollar class="w-6 h-6" /></span>
        <p class="text-sm text-line/70 max-w-56">Llena peso y tiempo de impresión y el precio aparece aquí.</p>
      </div>

      <div class="flex flex-wrap gap-2 mt-auto pt-5">
        <div class="relative group/quote inline-block">
          <AppButton size="sm" variant="ghost" class="gap-1" :loading="downloadingInternal" :disabled="!preview" @click="handleDownload()">
            <IconDocumentText class="w-4 h-4" /> PDF interno
          </AppButton>
          <div v-if="!preview" class="sm:absolute sm:bottom-full sm:left-0 sm:mb-1 sm:w-56 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 mt-1 sm:mt-0 sm:hidden sm:group-hover/quote:block sm:z-10">
            Primero llena peso y tiempo de impresión para ver el desglose.
          </div>
        </div>
        <AppButton size="sm" variant="ghost" class="gap-1" :loading="downloadingClient" :disabled="!preview" title="PDF sin desglose de costos, listo para enviar al cliente" @click="handleDownload('client')">
          <IconDocumentText class="w-4 h-4" /> PDF cliente
        </AppButton>
        <AppButton
          size="sm"
          :disabled="!preview"
          :title="preview ? 'Abre el chat del cliente en WhatsApp Web con un mensaje listo y descarga el PDF para que lo adjuntes' : 'Primero llena peso y tiempo de impresión'"
          @click="handleSendWhatsApp"
        >Enviar por WhatsApp</AppButton>
      </div>
    </AppCard>
    </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import AppCard from '@/components/ui/AppCard.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import ProfitPerHour from '@/components/ui/ProfitPerHour.vue'
import MinOrderNotice from '@/components/ui/MinOrderNotice.vue'
import MarketCeilingCheck from '@/components/ui/MarketCeilingCheck.vue'
import ClientTierPicker, { type ClientTierOption } from '@/components/ui/ClientTierPicker.vue'
import FinishLevelPicker, { finishMinutes } from '@/components/ui/FinishLevelPicker.vue'
import { IconUsers, IconXMark, IconDocumentText, IconCurrencyDollar } from '@/components/ui/icons'
import CostDonut from '@/components/ui/CostDonut.vue'
import { quoteCostSegments } from '@/utils/costSegments'
import QuotePiecesEditor, { type PieceDraft } from '@/components/ui/QuotePiecesEditor.vue'
import { piecesToItems, hoursToDhm } from '@/utils/quoteItems'
import { openWhatsAppWeb } from '@/utils/whatsapp'
import { calculateQuote, downloadQuickQuotePdf, listPrinters, listLaborTaskTypes, getBusinessConfig, listClientTiers } from '../services/adminService'
import { formatMXN, trimDecimal, fileBaseName, quotePdfFilename } from '@/utils/formatters'
import { extractErrorMessage } from '@/utils/errors'
import type { QuoteCalculation, Printer, LaborTaskType, LaborEntryInput } from '@/types'

const errorMessage = ref('')
const calculating = ref(false)
const downloadingInternal = ref(false)
const downloadingClient = ref(false)
const preview = ref<QuoteCalculation | null>(null)
const formErrors = ref<Record<string, string>>({})
const printers = ref<Printer[]>([])
const laborTaskTypes = ref<LaborTaskType[]>([])

const form = ref({
  customer_name: '',
  customer_phone: '',
  priority: 'NORMAL',
  weight_grams: '',
  print_time_days: '',
  print_time_hrs: '',
  print_time_mins: '',
  shipping_cost: '0',
  printer_id: '' as string | null,
  finish_level: 0,
  profit_margin_percentage: '200',
  labor_hourly_rate: '0',
  labor_unit: 'min' as 'min' | 'hrs',
  labor_minutes: {} as Record<string, string>,
  extra_workers: [] as { name: string; hourly_rate: string; minutes: string }[],
  items: [] as PieceDraft[],
})

const printTimeHours = computed(() => {
  const days = Number(form.value.print_time_days) || 0
  const hrs = Number(form.value.print_time_hrs) || 0
  const mins = Number(form.value.print_time_mins) || 0
  const total = days * 24 + hrs + mins / 60
  return total > 0 ? total.toFixed(2) : ''
})

function toMinutes(value: string): number {
  const n = Number(value)
  if (!n || n <= 0) return 0
  return form.value.labor_unit === 'hrs' ? n * 60 : n
}

const laborOwnMinutes = computed(() =>
  laborTaskTypes.value.reduce((sum, t) => sum + toMinutes(form.value.labor_minutes[t.id] ?? ''), 0)
)
const laborOwnCost = computed(() => (laborOwnMinutes.value / 60) * (Number(form.value.labor_hourly_rate) || 0))

const validExtraWorkers = computed(() =>
  form.value.extra_workers.filter(w => w.name.trim() && toMinutes(w.minutes) > 0 && Number(w.hourly_rate) > 0)
)
const extraWorkersMinutes = computed(() => validExtraWorkers.value.reduce((sum, w) => sum + toMinutes(w.minutes), 0))
const extraWorkersCost = computed(() =>
  validExtraWorkers.value.reduce((sum, w) => sum + (toMinutes(w.minutes) / 60) * Number(w.hourly_rate), 0)
)

const laborTotalMinutes = computed(() => laborOwnMinutes.value + extraWorkersMinutes.value)
const laborTotalCost = computed(() => (laborOwnCost.value + extraWorkersCost.value).toFixed(2))

const laborEntries = computed((): LaborEntryInput[] => {
  const entries: LaborEntryInput[] = []
  const rate = form.value.labor_hourly_rate || '0'
  for (const t of laborTaskTypes.value) {
    const minutes = toMinutes(form.value.labor_minutes[t.id] ?? '')
    if (minutes > 0) {
      entries.push({ task_type_id: t.id, worker_name: '', hourly_rate: rate, minutes: String(minutes) })
    }
  }
  for (const w of validExtraWorkers.value) {
    entries.push({ task_type_id: null, worker_name: w.name.trim(), hourly_rate: w.hourly_rate, minutes: String(toMinutes(w.minutes)) })
  }
  return entries
})

function addExtraWorker() {
  form.value.extra_workers.push({ name: '', hourly_rate: form.value.labor_hourly_rate, minutes: '' })
}

function removeExtraWorker(index: number) {
  form.value.extra_workers.splice(index, 1)
}

onMounted(async () => {
  try {
    const [printersData, taskTypesData, businessConfig, tiersData] = await Promise.all([
      listPrinters(true),
      listLaborTaskTypes(true),
      getBusinessConfig(),
      listClientTiers(),
    ])
    printers.value = printersData
    laborTaskTypes.value = taskTypesData
    form.value.labor_hourly_rate = trimDecimal(businessConfig.labor_cost_per_hour)
    clientTiers.value = tiersData.filter((t) => t.is_active).map((t) => ({ name: t.name, margin: trimDecimal(t.margin_percentage) }))
    // Arranca en el primer tipo (el de arriba en Configuración); sin tipos, en el margen default.
    form.value.profit_margin_percentage = String(clientTiers.value[0]?.margin ?? trimDecimal(businessConfig.profit_margin_percentage))
  } catch {
    errorMessage.value = 'No se pudo cargar el catálogo de impresoras/mano de obra — recarga la página antes de cotizar.'
  }
})

function validateForm(): boolean {
  formErrors.value = {}
  if (!form.value.customer_name.trim()) {
    formErrors.value.customer_name = 'Requerido'
  }
  if (!form.value.customer_phone.trim()) {
    formErrors.value.customer_phone = 'Requerido'
  }
  const weight = Number(form.value.weight_grams)
  if (!form.value.weight_grams || weight <= 0) {
    formErrors.value.weight_grams = 'Debe ser mayor a 0'
  }
  const negativeTime = [form.value.print_time_days, form.value.print_time_hrs, form.value.print_time_mins]
    .some(v => Number(v) < 0)
  if (negativeTime) {
    formErrors.value.print_time_hours = 'No puede ser negativo'
  } else if (!printTimeHours.value || Number(printTimeHours.value) <= 0) {
    formErrors.value.print_time_hours = 'El tiempo total debe ser mayor a 0'
  }
  if (Number(form.value.shipping_cost) < 0) {
    formErrors.value.shipping_cost = 'No puede ser negativo'
  }
  if (Number(form.value.labor_hourly_rate) < 0) {
    formErrors.value.labor_hourly_rate = 'No puede ser negativo'
  }
  if (Number(form.value.profit_margin_percentage) < 0) {
    formErrors.value.profit_margin_percentage = 'No puede ser negativo'
  }
  const negativeMinutes = Object.values(form.value.labor_minutes).some(v => Number(v) < 0)
  const negativeExtraWorker = form.value.extra_workers.some(
    w => Number(w.hourly_rate) < 0 || Number(w.minutes) < 0,
  )
  if (negativeMinutes || negativeExtraWorker) {
    formErrors.value.labor = 'Los minutos y tarifas de mano de obra no pueden ser negativos'
  }
  return Object.keys(formErrors.value).length === 0
}

function buildPayload() {
  return {
    weight_grams: form.value.weight_grams,
    print_time_hours: printTimeHours.value,
    shipping_cost: form.value.shipping_cost,
    priority: form.value.priority,
    printer_id: form.value.printer_id || null,
    finish_level: form.value.finish_level,
    labor_entries: laborEntries.value,
    profit_margin_percentage: form.value.profit_margin_percentage,
  }
}

// Cálculo en vivo: se recalcula solo, con una pausa corta, cada vez que cambia algo
// que afecta el precio. Solo corre con datos válidos para no mostrar errores a medio llenar.
const canCalculate = computed(() => {
  const f = form.value
  const negativeMinutes = Object.values(f.labor_minutes).some(v => Number(v) < 0)
  const negativeWorker = f.extra_workers.some(w => Number(w.hourly_rate) < 0 || Number(w.minutes) < 0)
  const nonNegative = [
    f.print_time_days, f.print_time_hrs, f.print_time_mins,
    f.shipping_cost, f.labor_hourly_rate, f.profit_margin_percentage,
  ].every(v => Number(v) >= 0)
  return Number(f.weight_grams) > 0 && Number(printTimeHours.value) > 0 && nonNegative && !negativeMinutes && !negativeWorker
})

let calcTimer: ReturnType<typeof setTimeout> | undefined
let calcSeq = 0 // descarta respuestas viejas si el usuario siguió escribiendo

async function calculateLive() {
  const seq = ++calcSeq
  calculating.value = true
  try {
    const result = await calculateQuote({ ...buildPayload(), full_payment_selected: false })
    if (seq !== calcSeq) return
    preview.value = result
    errorMessage.value = ''
  } catch (err: any) {
    if (seq !== calcSeq) return
    errorMessage.value = extractErrorMessage(err, 'Error al calcular')
  } finally {
    if (seq === calcSeq) calculating.value = false
  }
}

watch(
  () => JSON.stringify(buildPayload()),
  () => {
    clearTimeout(calcTimer)
    calcSeq++ // invalida cualquier respuesta en camino: el formulario ya cambió
    if (!canCalculate.value) {
      calculating.value = false
      preview.value = null
      return
    }
    calcTimer = setTimeout(calculateLive, 400)
  },
)

onBeforeUnmount(() => clearTimeout(calcTimer))

// Llena peso y tiempo con lo que trae el .gcode.3mf (todas las placas sumadas).
const sliceColorCount = ref(0)
const clientTiers = ref<ClientTierOption[]>([])
function fillFromSlice({ grams, hours, colors, supports, supportPieces }: { grams: number; hours: number; colors: string[]; supports: boolean; supportPieces: number }) {
  sliceColorCount.value = colors.length
  sliceSupportPieces.value = supportPieces
  // Con soportes, el acabado mínimo es Básico (incluye quitarlos): Crudo no cobraría ese tiempo.
  if (supports && form.value.finish_level < 1) form.value.finish_level = 1
  else if (supports) prefillFinishMinutes(form.value.finish_level)
  const t = hoursToDhm(hours)
  form.value.weight_grams = String(Math.round(grams * 100) / 100)
  form.value.print_time_days = t.days
  form.value.print_time_hrs = t.hrs
  form.value.print_time_mins = t.mins
}

// Abre el chat con el mensaje listo y descarga la copia cliente del PDF. La pestaña se abre
// antes de la descarga: después de un await el navegador la bloquea como emergente.
async function handleSendWhatsApp() {
  if (!preview.value || !validateForm()) return
  const name = form.value.customer_name.trim().split(' ')[0]
  const message =
    `Hola ${name}, te comparto tu cotización. Total: ${formatMXN(preview.value.total_price)}. ` +
    'Te mando el PDF aquí mismo; ahí vienen las opciones de pago y los datos para transferir.'
  openWhatsAppWeb(form.value.customer_phone, message)
  await handleDownload('client')
}

async function handleDownload(copy?: 'client') {
  if (!validateForm()) return
  const loadingRef = copy === 'client' ? downloadingClient : downloadingInternal
  loadingRef.value = true
  errorMessage.value = ''
  try {
    await downloadQuickQuotePdf(
      {
        ...buildPayload(),
        customer_name: form.value.customer_name.trim(),
        customer_phone: form.value.customer_phone.trim(),
        items: piecesToItems(form.value.items),
      },
      quotePdfFilename(
        fileBaseName(undefined, form.value.customer_name, form.value.items.find((i) => i.name.trim())?.name || 'Pieza 3D'),
        { internal: copy !== 'client' },
      ),
      copy,
    )
  } catch {
    errorMessage.value = 'Error al descargar el PDF. Intenta de nuevo.'
  } finally {
    loadingRef.value = false
  }
}
// Al cambiar el nivel de acabado, precarga los minutos de "Post-procesado" con el tiempo típico
// del nivel; el admin los puede corregir a mano (pieza grande = más tiempo).
// Piezas con soportes del último .gcode.3mf leído: suben los minutos sugeridos.
const sliceSupportPieces = ref(0)
watch(() => form.value.finish_level, (level) => prefillFinishMinutes(level))
function prefillFinishMinutes(level: number) {
  const task = laborTaskTypes.value.find((t) => /post/i.test(t.name))
  if (!task) return
  const minutes = finishMinutes(level, sliceSupportPieces.value)
  form.value.labor_minutes[task.id] = String(form.value.labor_unit === 'hrs' ? Number((minutes / 60).toFixed(2)) : minutes)
}

</script>

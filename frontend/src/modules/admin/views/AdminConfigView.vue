<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="mb-6">
      <h1 class="text-xl font-semibold text-fg">Configuración</h1>
      <p class="text-line text-sm mt-0.5">Costos, márgenes, horarios e instrucciones de pago</p>
    </div>

    <!-- Tabs -->
    <div class="flex gap-1 mb-6 bg-surface p-1 rounded-xl w-fit">
      <button
        v-for="tab in tabs"
        :key="tab.value"
        :class="[
          'px-4 py-2 text-sm rounded-lg transition-colors font-medium',
          activeTab === tab.value ? 'bg-line/10 text-fg' : 'text-line hover:text-fg',
        ]"
        @click="activeTab = tab.value"
      >
        {{ tab.label }}
      </button>
    </div>

    <!-- Tab: Configuración del negocio -->
    <template v-if="activeTab === 'config'">
      <div v-if="loadingConfig" class="h-64 bg-surface rounded-xl animate-pulse" />
      <form v-else-if="config" @submit.prevent="handleSaveConfig" class="space-y-4">
        <AppCard>
          <h2 class="text-sm font-medium text-line mb-4">Costos de producción</h2>
          <div class="grid grid-cols-2 gap-4">
            <AppInput v-model="config.material_cost_per_kg" label="Costo material (MXN/kg)" tooltip="Lo que te cuesta un kilo de filamento. Se usa cuando no eliges un material específico al cotizar o en un producto del catálogo." type="number" />
            <AppInput v-model="config.labor_cost_per_hour" label="Tarifa por hora por defecto (mano de obra)" tooltip="Cuánto cobras por una hora de TU trabajo (quitar soportes, lijar, empacar, atender al cliente). Al cotizar se precarga y la puedes cambiar solo para esa cotización." type="number" />
            <AppInput v-model="config.post_processing_cost_per_gram" label="Costo postprocesado (MXN/g)" tooltip="Consumibles de acabado por gramo de pieza: lija, primer, pintura, barniz. Nivel de acabado 2 lo cobra ×1, nivel 3 ×2 y nivel 4 ×3; los niveles 0 y 1 no lo cobran." type="number" />
            <AppInput v-model="config.packaging_cost" label="Costo empaque (MXN)" tooltip="Lo que gastas en empacar cada cotización (bolsa, caja, papel). Se suma una vez por cotización." type="number" />
            <AppInput v-model="config.failure_percentage" label="Porcentaje de riesgo (%)" tooltip="Colchón por impresiones que fallan y se repiten. Se aplica sobre el material y la luz. Ej: 10% = de cada 10 impresiones, cuentas con que una se pierde." type="number" />
          </div>

          <!-- Tarifa eléctrica con lookup CFE -->
          <div class="mt-4 pt-4 border-t border-line/20">
            <h3 class="text-xs font-medium text-line mb-3">Tarifa eléctrica</h3>
            <div class="flex flex-col sm:flex-row sm:items-end gap-3">
              <div class="flex-1">
                <AppInput v-model="config.electricity_rate_kwh" label="Tarifa actual (MXN/kWh)" tooltip="Lo que te cobra la CFE por kilowatt-hora. Con esto y los watts de la impresora se calcula la luz de cada impresión. Usa el botón de abajo para consultarla por código postal." type="number" />
              </div>
              <div class="flex-1">
                <label class="flex items-center gap-1 text-xs text-line mb-1">
                  Consultar por código postal
                  <InfoTooltip text="Escribe tu código postal y el sistema busca la zona y tarifa de la CFE para llenar la tarifa por kWh." />
                </label>
                <div class="flex gap-2">
                  <input
                    v-model="cfePostalCode"
                    maxlength="5"
                    placeholder="29000"
                    class="flex-1 bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg placeholder-line/50 focus:outline-none focus:ring-1 focus:ring-brand"
                    @keyup.enter="handleCfeLookup"
                  />
                  <AppButton size="sm" variant="secondary" :loading="lookingUpCfe" @click="handleCfeLookup">
                    Consultar
                  </AppButton>
                </div>
              </div>
            </div>

            <!-- Resultado del lookup -->
            <div v-if="cfeResult" class="mt-3 p-3 bg-cream/60 rounded-lg border border-line/20 text-sm">
              <div class="flex items-start justify-between gap-4">
                <div>
                  <p class="text-fg font-medium">Tarifa CFE {{ cfeResult.tariff_zone }}</p>
                  <p class="text-line/70 text-xs mt-0.5">{{ cfeResult.zone_description }}</p>
                  <p class="text-line text-xs mt-1">
                    Tarifa de referencia (bloque intermedio 2025):
                    <span class="text-fg font-medium">${{ cfeResult.rate_kwh }} MXN/kWh</span>
                  </p>
                  <p class="text-yellow-500/70 text-xs mt-1">
                    Referencia aproximada. Verifica tu tarifa real en tu recibo CFE.
                  </p>
                </div>
                <AppButton size="sm" @click="applyCfeRate">Aplicar</AppButton>
              </div>
            </div>
            <p v-if="cfeError" class="mt-2 text-xs text-danger">{{ cfeError }}</p>
          </div>
        </AppCard>
        <AppCard>
          <h2 class="text-sm font-medium text-line mb-4">Ganancia, descuentos e impuestos</h2>
          <div class="grid grid-cols-2 gap-4">
            <AppInput v-model="config.profit_margin_percentage" label="Margen por defecto (%)" tooltip="Ganancia que se usa si no hay ningún tipo de cliente activo. Ej: 200% = el precio es el costo más dos veces el costo." type="number" />
            <AppInput v-model="config.full_payment_discount_percentage" label="Descuento pago completo (%)" tooltip="Descuento si el cliente paga el 100% por adelantado en vez de 50% de anticipo. Sale en las opciones de pago del PDF." type="number" />
            <AppInput v-model="config.urgent_multiplier" label="Multiplicador urgente" tooltip="Por cuánto se multiplica el costo cuando la prioridad es Urgente (2 a 3 días hábiles). Ej: 1.30 = 30% más." type="number" />
            <AppInput v-model="config.express_multiplier" label="Multiplicador express" tooltip="Por cuánto se multiplica el costo cuando la prioridad es Express (1 a 2 días hábiles). Ej: 1.50 = 50% más." type="number" />
            <AppInput v-model="config.tax_percentage" label="IVA (%)" tooltip="Impuesto que se suma al precio antes del total. Ponlo en 0 si no facturas con IVA." type="number" />
            <AppInput v-model="config.min_profit_per_hour" label="Ganancia mínima por hora ($)" tooltip="Ganancia que debe dejar cada hora de impresora. Si una cotización no llega, se marca en rojo (solo avisa, no bloquea). También se usa en el dashboard y en Rentabilidad." type="number" />
            <AppInput v-model="config.min_order_amount" label="Pedido mínimo ($)" tooltip="Monto mínimo por encargo. Si una cotización queda abajo, se muestra un aviso (no bloquea). No aplica a piezas ya impresas." type="number" />
          </div>
          <p class="text-xs text-line/70 mt-2">Los márgenes por tipo de cliente (Público, Amigos, Mayoreo…) se editan abajo, en "Tipos de cliente". El IVA se aplica sobre el precio antes de impuestos; ponlo en 0 si no aplica en tu régimen fiscal.</p>
        </AppCard>
        <AppCard>
          <h2 class="text-sm font-medium text-line mb-1">Tipos de cliente</h2>
          <p class="text-xs text-line/70 mb-4">Cada tipo es un botón al cotizar, un precio en el catálogo de temporada y en la calculadora pública. El de arriba es el que se elige por defecto. Los cambios se guardan solos.</p>
          <AppAlert v-if="tiersError" type="error" :message="tiersError" class="mb-3" />
          <ul class="space-y-2 mb-4">
            <li v-for="(tier, i) in tiers" :key="tier.id" class="flex flex-wrap items-end gap-2 pb-2 border-b border-line/10">
              <div class="flex-1 min-w-[9rem]">
                <label :for="`tier-name-${tier.id}`" class="block text-xs text-line mb-1">Nombre</label>
                <input :id="`tier-name-${tier.id}`" v-model="tier.name" maxlength="50" class="w-full rounded-lg bg-ink border border-line/30 px-3 py-2 text-sm text-fg" @change="saveTier(tier)" />
              </div>
              <div class="w-28">
                <label :for="`tier-margin-${tier.id}`" class="block text-xs text-line mb-1">Margen (%)</label>
                <input :id="`tier-margin-${tier.id}`" v-model="tier.margin_percentage" type="number" min="0" max="999.99" class="w-full rounded-lg bg-ink border border-line/30 px-3 py-2 text-sm text-fg" @change="saveTier(tier)" />
              </div>
              <label class="flex items-center gap-1.5 text-xs text-line py-2">
                <input v-model="tier.is_active" type="checkbox" @change="saveTier(tier)" /> Activo
              </label>
              <div class="flex gap-1">
                <button type="button" class="px-2 py-2 rounded-lg text-xs text-line border border-line/20 hover:text-fg disabled:opacity-40" :disabled="i === 0" :aria-label="`Subir ${tier.name}`" @click="moveTier(i, -1)">↑</button>
                <button type="button" class="px-2 py-2 rounded-lg text-xs text-line border border-line/20 hover:text-fg disabled:opacity-40" :disabled="i === tiers.length - 1" :aria-label="`Bajar ${tier.name}`" @click="moveTier(i, 1)">↓</button>
                <button type="button" class="px-3 py-2 rounded-lg text-xs text-danger border border-line/20 hover:bg-danger/10" @click="removeTier(tier)">Eliminar</button>
              </div>
            </li>
            <li v-if="!tiers.length" class="text-xs text-line/70">Sin tipos de cliente: se cotiza con el margen por defecto.</li>
          </ul>
          <form class="flex flex-wrap items-end gap-2" @submit.prevent="addTier">
            <div class="flex-1 min-w-[9rem]">
              <label for="new-tier-name" class="block text-xs text-line mb-1">Nuevo tipo</label>
              <input id="new-tier-name" v-model="newTier.name" maxlength="50" placeholder="Ej. Familiares" class="w-full rounded-lg bg-ink border border-line/30 px-3 py-2 text-sm text-fg" />
            </div>
            <div class="w-28">
              <label for="new-tier-margin" class="block text-xs text-line mb-1">Margen (%)</label>
              <input id="new-tier-margin" v-model="newTier.margin_percentage" type="number" min="0" max="999.99" class="w-full rounded-lg bg-ink border border-line/30 px-3 py-2 text-sm text-fg" />
            </div>
            <AppButton type="submit" size="sm" :loading="addingTier" :disabled="!newTier.name.trim() || newTier.margin_percentage === ''" :title="!newTier.name.trim() || newTier.margin_percentage === '' ? 'Escribe el nombre y el margen para agregarlo' : undefined">Agregar</AppButton>
          </form>
        </AppCard>
        <AppCard>
          <h2 class="text-sm font-medium text-line mb-4">Plazos de pago</h2>
          <div class="grid grid-cols-2 gap-4">
            <AppInput v-model="config.deposit_deadline_hours" label="Plazo anticipo (horas)" tooltip="Cuántas horas tiene el cliente para pagar el anticipo después de aceptar. Pasado el plazo, el pedido se cancela solo; 24 h antes se manda un recordatorio." type="number" />
            <AppInput v-model="config.balance_deadline_days" label="Plazo saldo (días)" tooltip="Cuántos días tiene el cliente para pagar el resto cuando su pedido ya está listo." type="number" />
          </div>
        </AppCard>
        <AppCard>
          <h2 class="text-sm font-medium text-line mb-4">Contacto</h2>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <AppInput v-model="config.whatsapp_number" label="WhatsApp del negocio" tooltip="Tu número a 10 dígitos. Sale en el encabezado y pie de los PDFs, con un código QR que abre el chat. Déjalo vacío para no mostrarlo." type="tel" placeholder="961 693 0101" />
          </div>
          <p class="text-xs text-line/70 mt-2">Sale en los PDFs de cotización, con un código QR que abre el chat. Déjalo vacío para no mostrarlo.</p>
        </AppCard>
        <AppAlert :message="configError" />
        <AppAlert :message="configSuccess" variant="success" />
        <AppButton type="submit" :loading="savingConfig">Guardar configuración</AppButton>
      </form>
    </template>

    <!-- Tab: Instrucciones de pago -->
    <template v-if="activeTab === 'payment-instructions'">
      <div v-if="loadingInstructions" class="h-48 bg-surface rounded-xl animate-pulse" />
      <form v-else-if="instructions" @submit.prevent="handleSaveInstructions" class="space-y-4">
        <AppCard>
          <div class="space-y-4">
            <AppInput v-model="instructions.bank_name" label="Banco" tooltip="Sale en el recuadro 'Datos para transferir' del PDF que le mandas al cliente." placeholder="BBVA" />
            <AppInput v-model="instructions.account_holder" label="Titular de la cuenta" tooltip="El nombre al que el cliente transfiere. Sale en el PDF del cliente." placeholder="Tonko" />
            <AppInput v-model="instructions.account_number" label="Número de cuenta" tooltip="Opcional. Sale en el PDF del cliente si lo llenas." placeholder="1234567890" />
            <AppInput v-model="instructions.clabe" label="CLABE interbancaria" tooltip="18 dígitos para transferir desde cualquier banco. Sale en el PDF del cliente." placeholder="012345678901234567" />
            <AppInput v-model="instructions.card_number" label="Número de tarjeta" tooltip="Opcional, para depósitos en OXXO o tienda. Sale en el PDF del cliente si lo llenas." placeholder="1234 5678 9012 3456" />
            <div>
              <label for="adminconfig-notas-adicionales" class="flex items-center gap-1 text-sm font-medium text-line mb-1.5">
                Notas adicionales
                <InfoTooltip text="Instrucciones extra para el cliente al pagar, por ejemplo 'manda tu comprobante por WhatsApp'. Salen en el PDF del cliente." />
              </label>
              <textarea id="adminconfig-notas-adicionales"
                v-model="instructions.additional_notes"
                rows="3"
                class="w-full rounded-lg bg-surface border border-line/20 text-fg placeholder-line/50 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand resize-none"
                placeholder="Instrucciones para el cliente..."
              />
            </div>
          </div>
        </AppCard>
        <AppAlert :message="instructionsError" />
        <AppAlert :message="instructionsSuccess" variant="success" />
        <AppButton type="submit" :loading="savingInstructions">Guardar instrucciones</AppButton>
      </form>
    </template>

    <!-- Tab: Días festivos -->
    <template v-if="activeTab === 'holidays'">
      <div class="space-y-4">
        <AppCard>
          <h2 class="text-sm font-medium text-line mb-3">Agregar día festivo</h2>
          <div class="grid grid-cols-2 gap-3">
            <AppInput v-model="newHoliday.holiday_date" label="Fecha" tooltip="El día festivo. No cuenta como día hábil al calcular la fecha de entrega." type="date" />
            <AppInput v-model="newHoliday.holiday_name" label="Nombre" placeholder="Navidad" />
          </div>
          <div class="flex gap-4 mt-3 text-sm">
            <label class="flex items-center gap-2 text-line">
              <input type="checkbox" v-model="newHoliday.affects_shipping" class="rounded" />
              Afecta envíos
              <InfoTooltip text="Márcalo si ese día no se envían paquetes." />
            </label>
            <label class="flex items-center gap-2 text-line">
              <input type="checkbox" v-model="newHoliday.affects_pickup" class="rounded" />
              Afecta recolección
              <InfoTooltip text="Márcalo si ese día no se entregan pedidos en persona." />
            </label>
          </div>
          <AppButton size="sm" class="mt-3" :loading="creatingHoliday" @click="handleCreateHoliday">
            + Agregar
          </AppButton>
        </AppCard>

        <div v-if="loadingHolidays" class="h-32 bg-surface rounded-xl animate-pulse" />
        <AppCard v-else>
          <h2 class="text-sm font-medium text-line mb-3">Días festivos registrados</h2>
          <div v-if="holidays.length === 0" class="text-line/70 text-sm">No hay días festivos registrados.</div>
          <div v-else class="space-y-2">
            <div
              v-for="holiday in holidays"
              :key="holiday.id"
              class="flex items-center justify-between text-sm py-2 border-b border-line/20 last:border-0"
            >
              <div>
                <p class="text-fg">{{ holiday.holiday_name }}</p>
                <p class="text-line/70 text-xs">{{ formatDate(holiday.holiday_date) }}</p>
              </div>
              <AppButton size="sm" variant="danger" @click="deletingHoliday = holiday">Eliminar</AppButton>
            </div>
          </div>
        </AppCard>
        <AppAlert :message="holidaysError" />
      </div>
    </template>

    <!-- Modal: confirmar eliminar día festivo -->
    <div
      v-if="deletingHoliday"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="deletingHoliday = null"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-2">Eliminar día festivo</h2>
        <p class="text-sm text-line mb-4">
          ¿Eliminar <strong class="text-fg">{{ deletingHoliday.holiday_name }}</strong>
          ({{ formatDate(deletingHoliday.holiday_date) }})? Esta acción no se puede deshacer.
        </p>
        <div class="flex gap-2">
          <AppButton variant="ghost" class="flex-1" @click="deletingHoliday = null">Cancelar</AppButton>
          <AppButton variant="danger" class="flex-1" :loading="deletingHolidayInFlight" @click="handleDeleteHoliday">
            Eliminar
          </AppButton>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { ref, onMounted } from 'vue'
import AppCard from '@/components/ui/AppCard.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import {
  getBusinessConfig, updateBusinessConfig,
  getPaymentInstructions, updatePaymentInstructions,
  listHolidays, createHoliday, deleteHoliday,
  lookupElectricityRate,
} from '../services/adminService'
import type { CfeRateLookup, ClientTier } from '../services/adminService'
import { listClientTiers, createClientTier, updateClientTier, deleteClientTier } from '../services/adminService'
import { formatDate, trimDecimal } from '@/utils/formatters'
import { setMinimums } from '@/utils/pricingRules'
import { extractErrorMessage } from '@/utils/errors'
import type { BusinessConfig, PaymentInstructions } from '@/types'

const activeTab = ref('config')
const tabs = [
  { value: 'config', label: 'Costos y márgenes' },
  { value: 'payment-instructions', label: 'Instrucciones de pago' },
  { value: 'holidays', label: 'Días festivos' },
]

// --- Config ---
const config = ref<BusinessConfig | null>(null)
const loadingConfig = ref(true)
const savingConfig = ref(false)
const configError = ref('')
const configSuccess = ref('')

// --- Tipos de cliente ---
const tiers = ref<ClientTier[]>([])
const tiersError = ref('')
const newTier = ref({ name: '', margin_percentage: '' })
const addingTier = ref(false)

async function loadTiers() {
  try {
    tiers.value = (await listClientTiers()).map((t) => ({ ...t, margin_percentage: trimDecimal(t.margin_percentage) }))
  } catch (err) {
    tiersError.value = extractErrorMessage(err, 'No se pudieron cargar los tipos de cliente.')
  }
}

async function saveTier(tier: ClientTier) {
  tiersError.value = ''
  try {
    await updateClientTier(tier.id, { name: tier.name, margin_percentage: tier.margin_percentage, is_active: tier.is_active, display_order: tier.display_order })
  } catch (err) {
    tiersError.value = extractErrorMessage(err, 'No se pudo guardar el tipo de cliente.')
    await loadTiers()
  }
}

async function moveTier(i: number, step: number) {
  const list = tiers.value
  ;[list[i], list[i + step]] = [list[i + step], list[i]]
  list.forEach((t, order) => (t.display_order = order))
  await Promise.all([saveTier(list[i]), saveTier(list[i + step])])
}

async function addTier() {
  if (addingTier.value) return
  addingTier.value = true
  tiersError.value = ''
  try {
    await createClientTier({ ...newTier.value, display_order: tiers.value.length })
    newTier.value = { name: '', margin_percentage: '' }
    await loadTiers()
  } catch (err) {
    tiersError.value = extractErrorMessage(err, 'No se pudo agregar el tipo de cliente.')
  } finally {
    addingTier.value = false
  }
}

// Sin confirmación: las cotizaciones ya hechas guardan su margen, borrar un tipo no cambia nada pasado.
async function removeTier(tier: ClientTier) {
  tiersError.value = ''
  try {
    await deleteClientTier(tier.id)
    tiers.value = tiers.value.filter((t) => t.id !== tier.id)
  } catch (err) {
    tiersError.value = extractErrorMessage(err, 'No se pudo eliminar el tipo de cliente.')
  }
}

// --- Instrucciones de pago ---
const instructions = ref<PaymentInstructions | null>(null)
const loadingInstructions = ref(true)
const savingInstructions = ref(false)
const instructionsError = ref('')
const instructionsSuccess = ref('')

// --- Lookup tarifa CFE ---
const cfePostalCode = ref('')
const cfeResult = ref<CfeRateLookup | null>(null)
const cfeError = ref('')
const lookingUpCfe = ref(false)

async function handleCfeLookup() {
  if (!cfePostalCode.value || cfePostalCode.value.length !== 5) {
    cfeError.value = 'Ingresa un CP de 5 dígitos.'
    return
  }
  lookingUpCfe.value = true
  cfeError.value = ''
  cfeResult.value = null
  try {
    cfeResult.value = await lookupElectricityRate(cfePostalCode.value)
  } catch (err: any) {
    cfeError.value = extractErrorMessage(err, 'No se encontró información para ese CP.')
  } finally {
    lookingUpCfe.value = false
  }
}

function applyCfeRate() {
  if (config.value && cfeResult.value) {
    config.value.electricity_rate_kwh = trimDecimal(cfeResult.value.rate_kwh)
  }
}

// Los campos decimales del negocio llegan del backend con ceros fijos
// ("330.00", "10.00") — se limpian para edición, el usuario decide cuándo
// usar decimales.
const CONFIG_DECIMAL_FIELDS = [
  'material_cost_per_kg', 'electricity_rate_kwh', 'labor_cost_per_hour',
  'post_processing_cost_per_gram', 'packaging_cost', 'failure_percentage',
  'profit_margin_percentage',
  'urgent_multiplier', 'express_multiplier',
  'full_payment_discount_percentage', 'tax_percentage',
  'min_profit_per_hour', 'min_order_amount',
] as const

function trimConfigDecimals(cfg: BusinessConfig): BusinessConfig {
  setMinimums(cfg)
  for (const field of CONFIG_DECIMAL_FIELDS) {
    cfg[field] = trimDecimal(cfg[field])
  }
  return cfg
}

// --- Días festivos ---
const holidays = ref<any[]>([])
const loadingHolidays = ref(true)
const creatingHoliday = ref(false)
const holidaysError = ref('')
const newHoliday = ref({ holiday_date: '', holiday_name: '', affects_shipping: true, affects_pickup: true })
const deletingHoliday = ref<any | null>(null)
const deletingHolidayInFlight = ref(false)

onMounted(async () => {
  const [c, i, h] = await Promise.allSettled([
    getBusinessConfig(),
    getPaymentInstructions(),
    listHolidays(),
  ])
  if (c.status === 'fulfilled') config.value = trimConfigDecimals(c.value)
  loadingConfig.value = false
  if (i.status === 'fulfilled') instructions.value = i.value
  loadingInstructions.value = false
  if (h.status === 'fulfilled') holidays.value = h.value
  loadingHolidays.value = false
  await loadTiers()
})

async function handleSaveConfig() {
  if (!config.value) return
  savingConfig.value = true
  configError.value = ''
  configSuccess.value = ''
  try {
    config.value = trimConfigDecimals(await updateBusinessConfig(config.value))
    configSuccess.value = 'Configuración guardada correctamente.'
  } catch (err: any) {
    configError.value = extractErrorMessage(err, 'Error al guardar')
  } finally {
    savingConfig.value = false
  }
}

async function handleSaveInstructions() {
  if (!instructions.value) return
  savingInstructions.value = true
  instructionsError.value = ''
  instructionsSuccess.value = ''
  try {
    instructions.value = await updatePaymentInstructions(instructions.value)
    instructionsSuccess.value = 'Instrucciones guardadas correctamente.'
  } catch (err: any) {
    instructionsError.value = extractErrorMessage(err, 'Error al guardar')
  } finally {
    savingInstructions.value = false
  }
}

async function handleCreateHoliday() {
  if (creatingHoliday.value) return
  creatingHoliday.value = true
  holidaysError.value = ''
  try {
    await createHoliday(newHoliday.value)
    holidays.value = await listHolidays()
    newHoliday.value = { holiday_date: '', holiday_name: '', affects_shipping: true, affects_pickup: true }
  } catch (err: any) {
    holidaysError.value = extractErrorMessage(err, 'Error al agregar')
  } finally {
    creatingHoliday.value = false
  }
}

async function handleDeleteHoliday() {
  if (!deletingHoliday.value) return
  const id = deletingHoliday.value.id
  deletingHolidayInFlight.value = true
  try {
    await deleteHoliday(id)
    holidays.value = holidays.value.filter(h => h.id !== id)
    deletingHoliday.value = null
  } catch (err: any) {
    holidaysError.value = extractErrorMessage(err, 'Error al eliminar')
  } finally {
    deletingHolidayInFlight.value = false
  }
}
</script>

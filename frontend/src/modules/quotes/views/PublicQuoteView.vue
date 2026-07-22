<template>
  <div class="min-h-screen bg-cream py-10 px-4">
    <div class="w-full max-w-2xl mx-auto">
      <div class="text-center mb-6">
        <h1 class="text-2xl font-bold text-white">Cotización exprés</h1>
        <p class="text-line text-sm mt-1">Calcula tu precio de venta en vivo, campo por campo — nada viene precargado</p>
      </div>

      <!-- STL opcional: solo para autocompletar peso/tiempo -->
      <div class="mb-4">
        <button
          type="button"
          class="w-full flex items-center justify-between px-4 py-2.5 rounded-lg border border-line/20 bg-surface text-line text-sm hover:border-line/30 transition-colors"
          @click="showStl = !showStl"
        >
          <span class="inline-flex items-center gap-2"><IconArrowUpTray class="w-4 h-4 text-brand shrink-0" /> ¿Tienes el archivo STL? Súbelo para autocompletar peso y tiempo</span>
          <IconChevronDown :class="['w-4 h-4 transition-transform', showStl ? 'rotate-180' : '']" />
        </button>
        <div
          v-if="showStl"
          :class="[
            'mt-2 border-2 border-dashed rounded-xl p-6 text-center transition-colors cursor-pointer',
            dragging ? 'border-brand bg-brand/10' : 'border-line/20 hover:border-line/30',
          ]"
          @click="fileInput?.click()"
          @dragover.prevent="dragging = true"
          @dragleave.prevent="dragging = false"
          @drop.prevent="handleDrop"
        >
          <input type="file" accept=".stl" class="hidden" ref="fileInput" @change="handleFileSelected" />
          <div v-if="stlLoading" class="space-y-2">
            <div class="inline-block w-6 h-6 border-2 border-brand border-t-transparent rounded-full animate-spin" />
            <p class="text-line text-sm">Analizando archivo...</p>
          </div>
          <div v-else>
            <IconArrowUpTray class="w-6 h-6 text-line/50 mx-auto mb-2" />
            <p class="text-line text-sm">Arrastra tu archivo STL aquí o haz clic para seleccionarlo</p>
            <p class="text-line/70 text-xs mt-1">Máximo 8 MB · Solo formato STL binario</p>
          </div>
        </div>
        <p v-if="stlError" class="mt-2 text-xs text-red-400">{{ stlError }}</p>
        <p v-if="stlAppliedNote" class="mt-2 text-xs text-green-400">{{ stlAppliedNote }}</p>
      </div>

      <div class="space-y-4">
        <!-- Costos de material -->
        <Card :icon="IconPackage" title="Costos de material" subtitle="Filamento utilizado" :value="materialCost">
          <div class="grid grid-cols-3 gap-3 mb-3">
            <div>
              <label class="block text-xs text-line mb-1">Tipo de material</label>
              <select v-model="materialType" :class="inputCls">
                <option value="">Selecciona</option>
                <option v-for="m in materialTypes" :key="m.value" :value="m.value">{{ m.label }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs text-line mb-1">Gramos</label>
              <input v-model="weightGrams" type="number" placeholder="0" :class="inputCls" />
            </div>
            <div class="grid grid-cols-2 gap-2">
              <div>
                <label class="block text-xs text-line mb-1">$/carrete</label>
                <input v-model="spoolPrice" type="number" placeholder="0" :class="inputCls" />
              </div>
              <div>
                <label class="block text-xs text-line mb-1">g/carrete</label>
                <input v-model="spoolGrams" type="number" placeholder="1000" :class="inputCls" />
              </div>
            </div>
          </div>
          <label class="flex items-center gap-2 cursor-pointer w-fit">
            <input type="checkbox" v-model="multicolor" class="rounded border-line/30 bg-ink text-brand" />
            <span class="text-sm text-line">Impresión multicolor</span>
          </label>
        </Card>

        <!-- Costo de diseño -->
        <Card :icon="IconPencil" title="Costo de diseño" subtitle="Diseño propio o comprado" :value="designCost">
          <label class="flex items-center gap-2 cursor-pointer w-fit mb-3">
            <input type="checkbox" v-model="chargeDesign" class="rounded border-line/30 bg-ink text-brand" />
            <span class="text-sm text-line">Cobrar por diseño</span>
          </label>
          <div v-if="chargeDesign" class="w-40">
            <label class="block text-xs text-line mb-1">Costo de diseño (MXN)</label>
            <input v-model="designCostInput" type="number" placeholder="0" :class="inputCls" />
          </div>
        </Card>

        <!-- Mano de obra -->
        <Card :icon="IconClock" title="Mano de obra" subtitle="Tiempo de trabajo manual" :value="laborTotalCost">
          <div class="grid grid-cols-2 gap-3 mb-3">
            <div>
              <label class="block text-xs text-line mb-1">Tarifa por hora</label>
              <input v-model="laborHourlyRate" type="number" placeholder="0" :class="inputCls" />
            </div>
            <div>
              <label class="block text-xs text-line mb-1">Unidad</label>
              <div class="flex rounded-lg border border-line/20 overflow-hidden text-xs">
                <button type="button" :class="laborUnit === 'min' ? 'bg-brand text-accent-ink' : 'bg-ink text-line'" class="flex-1 py-2" @click="laborUnit = 'min'">Min</button>
                <button type="button" :class="laborUnit === 'hrs' ? 'bg-brand text-accent-ink' : 'bg-ink text-line'" class="flex-1 py-2" @click="laborUnit = 'hrs'">Hrs</button>
              </div>
            </div>
          </div>

          <div v-if="laborTaskTypes.length > 0" class="grid grid-cols-3 gap-2 mb-2">
            <div v-for="t in laborTaskTypes" :key="t.id">
              <label class="block text-[10px] text-line/70 mb-1">{{ t.name }} ({{ laborUnit }})</label>
              <input v-model="laborMinutes[t.id]" type="number" placeholder="0" :class="inputCls" />
            </div>
          </div>

          <p class="text-xs text-line/70 mb-3">Mi tiempo: {{ ownMinutes }} minutos | {{ formatMXN(ownLaborCost) }}</p>

          <div class="border border-dashed border-brand/40 rounded-lg p-3">
            <p class="text-xs text-brand mb-2 inline-flex items-center gap-1"><IconUsers class="w-3.5 h-3.5" /> Agregar trabajador extra</p>
            <div v-for="(w, i) in extraWorkers" :key="i" class="grid grid-cols-4 gap-2 mb-2 items-center">
              <input v-model="w.name" placeholder="Nombre" class="col-span-2" :class="inputCls" />
              <input v-model="w.hourly_rate" type="number" placeholder="$/hr" :class="inputCls" />
              <div class="flex gap-1">
                <input v-model="w.minutes" type="number" :placeholder="laborUnit" :class="inputCls" />
                <button type="button" class="text-red-400 hover:text-red-300 text-xs px-1" aria-label="Quitar trabajador" @click="extraWorkers.splice(i, 1)"><IconXMark class="w-3.5 h-3.5" /></button>
              </div>
            </div>
            <button type="button" class="w-full py-2 rounded-lg bg-line/10 text-line text-xs font-medium hover:bg-line/20 transition-colors" @click="extraWorkers.push({ name: '', hourly_rate: laborHourlyRate, minutes: '' })">+ Agregar trabajador</button>
          </div>

          <p class="text-xs text-line/70 mt-3 pt-2 border-t border-line/20">Total: {{ ownMinutes + extraWorkersMinutes }} min · {{ formatMXN(laborTotalCost) }}</p>
        </Card>

        <!-- Electricidad -->
        <Card :icon="IconBolt" title="Electricidad" subtitle="Consumo energético" :value="energyCost">
          <div class="grid grid-cols-3 gap-3 mb-3">
            <div>
              <label class="block text-xs text-line mb-1">Tiempo de impresión</label>
              <div class="grid grid-cols-3 gap-1.5">
                <input v-model="printDays" type="number" placeholder="0" :class="inputCls" />
                <input v-model="printHrs" type="number" placeholder="0" :class="inputCls" />
                <input v-model="printMins" type="number" placeholder="0" :class="inputCls" />
              </div>
              <div class="grid grid-cols-3 gap-1.5 text-[10px] text-line/60 text-center mt-0.5">
                <span>días</span><span>horas</span><span>min</span>
              </div>
            </div>
            <div>
              <label class="block text-xs text-line mb-1">Tarifa de electricidad ($/kWh)</label>
              <input v-model="electricityRate" type="number" placeholder="0" :class="inputCls" />
            </div>
            <div>
              <label class="block text-xs text-line mb-1">Potencia de la impresora (W)</label>
              <input v-model="printerPowerWatts" type="number" placeholder="0" :class="inputCls" />
            </div>
          </div>

          <div class="flex items-end gap-2 mb-2">
            <div class="flex-1">
              <label class="block text-xs text-line mb-1">Código postal (opcional)</label>
              <input v-model="postalCode" placeholder="29000" maxlength="5" :class="inputCls" />
            </div>
            <button type="button" :disabled="cfeLoading" class="px-3 py-2 rounded-lg bg-line/10 text-line text-sm hover:bg-line/20 transition-colors disabled:opacity-50" @click="handleCfeLookup">
              {{ cfeLoading ? 'Buscando...' : 'Buscar tarifa' }}
            </button>
          </div>
          <p v-if="cfeError" class="text-xs text-red-400 mb-1">{{ cfeError }}</p>
          <p v-if="cfeResult" class="text-xs text-green-400 mb-1">Zona detectada: {{ cfeResult.zone_description }} · Tarifa ${{ cfeResult.rate_kwh }}/kWh</p>

          <p class="text-xs text-line/70">Consumo de energía: {{ energyKwh.toFixed(3) }} kWh</p>
        </Card>

        <!-- Depreciación de impresora -->
        <Card :icon="IconTrendingDown" title="Depreciación de impresora" subtitle="Desgaste del equipo" :value="depreciationCost">
          <div class="grid grid-cols-2 gap-3 mb-2">
            <div>
              <label class="block text-xs text-line mb-1">Costo de la impresora</label>
              <input v-model="printerCost" type="number" placeholder="0" :class="inputCls" />
            </div>
            <div>
              <label class="block text-xs text-line mb-1">Vida útil estimada (hrs)</label>
              <input v-model="printerLifetimeHours" type="number" placeholder="0" :class="inputCls" />
            </div>
          </div>
          <p class="text-xs text-line/70">Costo por hora: {{ formatMXN(depreciationCostPerHour) }}/hr</p>
        </Card>

        <!-- Alquiler y gastos fijos -->
        <Card :icon="IconHome" title="Alquiler y gastos fijos" subtitle="Costos operativos mensuales" :value="fixedCostPerPiece">
          <div class="grid grid-cols-2 gap-3 mb-2">
            <div>
              <label class="block text-xs text-line mb-1">Gastos mensuales</label>
              <input v-model="monthlyFixedCosts" type="number" placeholder="0" :class="inputCls" />
            </div>
            <div>
              <label class="block text-xs text-line mb-1">Piezas por mes</label>
              <input v-model="piecesPerMonth" type="number" placeholder="0" :class="inputCls" />
            </div>
          </div>
          <p class="text-xs text-line/70">Gasto mensual total: {{ formatMXN(Number(monthlyFixedCosts) || 0) }}</p>
        </Card>

        <!-- Envío y empaque -->
        <Card :icon="IconTruck" title="Envío y empaque" subtitle="Caja y costo de envío" :value="shippingCardTotal">
          <div class="grid grid-cols-2 gap-3 mb-3">
            <div>
              <label class="block text-xs text-line mb-1">Costo de caja o empaque</label>
              <input v-model="packagingCost" type="number" placeholder="0" :class="inputCls" />
            </div>
            <div>
              <label class="block text-xs text-line mb-1">Costo de envío</label>
              <input v-model="shippingCostInput" type="number" placeholder="0" :class="inputCls" />
            </div>
          </div>
          <label class="block text-xs text-line mb-1">¿Quién paga el envío?</label>
          <select v-model="whoPaysShipping" :class="inputCls">
            <option value="none">Sin envío / entrega en persona</option>
            <option value="business">Yo lo pago (incluido en el precio)</option>
            <option value="customer">El cliente lo paga aparte</option>
          </select>
          <p v-if="whoPaysShipping === 'none'" class="text-xs text-brand mt-2">No hay costo de envío (entrega en persona o el cliente recoge)</p>
        </Card>

        <!-- Otros costos -->
        <Card :icon="IconPlus" title="Otros costos" subtitle="Tornillos, insertos, extras" :value="otherCostsTotal">
          <div v-for="(c, i) in otherCosts" :key="i" class="flex items-center gap-2 mb-2">
            <span class="flex-1 text-sm text-line">{{ c.name }}</span>
            <span class="text-sm text-white">{{ formatMXN(Number(c.amount) || 0) }}</span>
            <button type="button" class="text-red-400 hover:text-red-300 text-xs px-1" aria-label="Quitar costo" @click="otherCosts.splice(i, 1)"><IconXMark class="w-3.5 h-3.5" /></button>
          </div>
          <div class="flex gap-2">
            <div class="flex-1"><input v-model="newOtherCostName" placeholder="Nombre del costo" :class="inputCls" /></div>
            <div class="w-28"><input v-model="newOtherCostAmount" type="number" placeholder="0.00" :class="inputCls" /></div>
            <button type="button" class="px-3 py-2 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors" @click="addOtherCost">+ Agregar</button>
          </div>
        </Card>

        <!-- Impuestos y plataforma -->
        <Card :icon="IconDocumentText" title="Impuestos y plataforma" subtitle="Configuración de venta">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs text-line mb-1">Impuesto de venta (%)</label>
              <input v-model="taxPercentage" type="number" placeholder="0" :class="inputCls" />
            </div>
            <div>
              <label class="block text-xs text-line mb-1">Plataforma de venta</label>
              <select v-model="platform" :class="inputCls">
                <option v-for="p in platforms" :key="p.value" :value="p.value">{{ p.label }}</option>
              </select>
            </div>
          </div>
          <div v-if="platform === 'OTHER'" class="w-40 mt-2">
            <label class="block text-xs text-line mb-1">Comisión (%)</label>
            <input v-model="customPlatformCommission" type="number" placeholder="0" :class="inputCls" />
          </div>
        </Card>

        <!-- Precio final -->
        <div class="bg-surface border border-brand/30 rounded-2xl p-6">
          <div class="flex items-center gap-3 mb-4">
            <div class="w-9 h-9 rounded-lg bg-brand/15 flex items-center justify-center text-brand shrink-0"><IconCurrencyDollar class="w-5 h-5" /></div>
            <h2 class="text-white font-semibold">Precio final</h2>
          </div>

          <div class="mb-4">
            <div class="flex justify-between text-sm mb-1">
              <span class="text-line">Margen de ganancia</span>
              <span class="text-brand font-semibold">{{ marginPercentage }}%</span>
            </div>
            <input v-model.number="marginPercentage" type="range" min="0" max="300" step="5" class="w-full accent-brand" />
          </div>

          <div class="space-y-1.5 text-sm mb-3">
            <div v-if="materialCost > 0" class="flex justify-between text-line"><span>Costo de material</span><span>{{ formatMXN(materialCost) }}</span></div>
            <div v-if="designCost > 0" class="flex justify-between text-line"><span>Costo de diseño</span><span>{{ formatMXN(designCost) }}</span></div>
            <div v-if="laborTotalCost > 0" class="flex justify-between text-line"><span>Mano de obra</span><span>{{ formatMXN(laborTotalCost) }}</span></div>
            <div v-if="energyCost > 0" class="flex justify-between text-line"><span>Electricidad</span><span>{{ formatMXN(energyCost) }}</span></div>
            <div v-if="depreciationCost > 0" class="flex justify-between text-line"><span>Depreciación</span><span>{{ formatMXN(depreciationCost) }}</span></div>
            <div v-if="fixedCostPerPiece > 0" class="flex justify-between text-line"><span>Alquiler y gastos</span><span>{{ formatMXN(fixedCostPerPiece) }}</span></div>
            <div v-if="shippingCardTotal > 0" class="flex justify-between text-line"><span>Empaque y envío</span><span>{{ formatMXN(shippingCardTotal) }}</span></div>
            <div v-if="otherCostsTotal > 0" class="flex justify-between text-line"><span>Otros costos</span><span>{{ formatMXN(otherCostsTotal) }}</span></div>
          </div>

          <div class="space-y-1.5 text-sm pt-2 border-t border-line/20 mb-4">
            <div class="flex justify-between text-line"><span>Subtotal</span><span>{{ formatMXN(subtotal) }}</span></div>
            <div class="flex justify-between text-line"><span>+ Margen ({{ marginPercentage }}%)</span><span>{{ formatMXN(marginAmount) }}</span></div>
          </div>

          <div class="flex items-center justify-between mb-4">
            <span class="text-sm text-line">Cantidad de piezas</span>
            <div class="flex items-center gap-3">
              <button type="button" class="w-7 h-7 rounded-lg bg-line/10 text-white hover:bg-line/20" @click="quantity = Math.max(1, quantity - 1)">−</button>
              <span class="text-white font-semibold w-6 text-center">{{ quantity }}</span>
              <button type="button" class="w-7 h-7 rounded-lg bg-line/10 text-white hover:bg-line/20" @click="quantity += 1">+</button>
            </div>
          </div>

          <div class="grid grid-cols-2 gap-3 mb-3">
            <div class="bg-ink rounded-xl p-3 border border-line/20">
              <p class="text-xs text-line/70 mb-1">Total que paga el cliente</p>
              <p class="text-green-400 font-bold text-xl">{{ formatMXN(clientTotalBatch) }}</p>
              <p class="text-[10px] text-line/60 mt-0.5">IVA incluido</p>
            </div>
            <div class="bg-ink rounded-xl p-3 border border-line/20">
              <p class="text-xs text-line/70 mb-1">Total que gano yo</p>
              <p class="text-green-400 font-bold text-xl">{{ formatMXN(profitBatch) }}</p>
              <p class="text-[10px] text-line/60 mt-0.5">Por pieza vendida{{ quantity > 1 ? ` × ${quantity}` : '' }}</p>
            </div>
          </div>

          <div class="text-xs text-line/70 space-y-1 mb-4">
            <div class="flex justify-between"><span>Precio base:</span><span>{{ formatMXN(priceBase) }}</span></div>
            <div v-if="taxAmount > 0" class="flex justify-between"><span>Impuestos ({{ taxPercentage || 0 }}%):</span><span>{{ formatMXN(taxAmount) }}</span></div>
            <div v-if="platformCommissionAmount > 0" class="flex justify-between"><span>Comisión de plataforma:</span><span>{{ formatMXN(platformCommissionAmount) }}</span></div>
          </div>

          <div class="rounded-lg border border-line/20 bg-ink px-4 py-3 text-xs text-line mb-4">
            <span class="font-medium text-white">Envío:</span>
            {{ whoPaysShipping === 'none' ? 'Sin envío (entrega en persona)' : whoPaysShipping === 'customer' ? 'El cliente lo paga aparte' : 'Incluido en el precio' }}
          </div>

          <CostDonut :segments="donutSegments" />

          <div class="mt-4 space-y-3">
            <div>
              <label class="block text-xs text-line mb-1">Nombre del proyecto (opcional, para el PDF)</label>
              <input v-model="projectName" placeholder="Ej: Figura Dragón para Juan" :class="inputCls" />
            </div>
            <button type="button" :disabled="pdfLoading" class="w-full px-4 py-3 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors disabled:opacity-50 inline-flex items-center justify-center gap-2" @click="downloadPdf">
              <IconArrowDownTray class="w-4 h-4" /> {{ pdfLoading ? 'Generando PDF...' : 'Descargar cotización PDF' }}
            </button>
            <p v-if="pdfError" class="text-xs text-red-400">{{ pdfError }}</p>
          </div>
        </div>

        <div class="rounded-lg border border-yellow-800 bg-yellow-900/40 px-4 py-3 text-xs text-yellow-300">
          Este es un estimado que tú mismo capturas — el precio final depende de los valores reales que ingreses arriba.
        </div>

        <RouterLink
          to="/register"
          class="block w-full px-4 py-3 rounded-lg bg-surface border border-line/20 text-line text-sm font-medium hover:bg-line/10 transition-colors text-center"
        >Crear cuenta para pedir</RouterLink>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, h, defineComponent } from 'vue'
import { RouterLink } from 'vue-router'
import api from '@/services/api'
import { formatMXN } from '@/utils/formatters'
import {
  IconPackage,
  IconPencil,
  IconClock,
  IconBolt,
  IconTrendingDown,
  IconHome,
  IconTruck,
  IconPlus,
  IconDocumentText,
  IconCurrencyDollar,
  IconUsers,
  IconXMark,
  IconArrowUpTray,
  IconArrowDownTray,
  IconChevronDown,
} from '@/components/ui/icons'

const inputCls = 'w-full rounded-lg bg-ink border border-line/20 text-white placeholder-line/50 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand'

// Tarjeta reutilizada para cada bloque de costo — ícono + título + subtítulo + valor en vivo a la derecha.
const Card = defineComponent({
  props: { icon: [Object, Function], title: String, subtitle: String, value: { type: Number, required: false, default: null } },
  setup(props, { slots }) {
    return () =>
      h('div', { class: 'bg-surface border border-line/20 rounded-2xl p-5' }, [
        h('div', { class: 'flex items-center justify-between mb-3' }, [
          h('div', { class: 'flex items-center gap-3' }, [
            h('div', { class: 'w-9 h-9 rounded-lg bg-brand/15 flex items-center justify-center text-brand shrink-0' }, [
              h(props.icon as any, { class: 'w-5 h-5' }),
            ]),
            h('div', [
              h('p', { class: 'text-white font-medium text-sm' }, props.title),
              h('p', { class: 'text-line/70 text-xs' }, props.subtitle),
            ]),
          ]),
          props.value != null ? h('span', { class: 'text-green-400 font-semibold' }, formatMXN(props.value)) : null,
        ]),
        h('div', slots.default ? slots.default() : []),
      ])
  },
})

// Dona SVG nativa (sin librería) para la distribución de costos.
const CostDonut = defineComponent({
  props: { segments: { type: Array as () => { label: string; value: number; color: string }[], required: true } },
  setup(props) {
    return () => {
      const total = props.segments.reduce((s, seg) => s + seg.value, 0)
      if (total <= 0) return null
      const r = 40
      const c = 2 * Math.PI * r
      let offset = 0
      const circles = props.segments
        .filter((seg) => seg.value > 0)
        .map((seg) => {
          const frac = seg.value / total
          const dash = frac * c
          const el = h('circle', {
            cx: 50,
            cy: 50,
            r,
            fill: 'none',
            stroke: seg.color,
            'stroke-width': 14,
            'stroke-dasharray': `${dash} ${c - dash}`,
            'stroke-dashoffset': -offset,
            transform: 'rotate(-90 50 50)',
          })
          offset += dash
          return el
        })
      return h('div', { class: 'mt-4' }, [
        h('p', { class: 'text-xs text-line/70 mb-2 text-center' }, 'Distribución de costos'),
        h('div', { class: 'flex items-center gap-4' }, [
          h('svg', { viewBox: '0 0 100 100', class: 'w-24 h-24 shrink-0' }, circles),
          h(
            'div',
            { class: 'flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-line' },
            props.segments
              .filter((seg) => seg.value > 0)
              .map((seg) =>
                h('span', { class: 'flex items-center gap-1' }, [
                  h('span', { class: 'w-2 h-2 rounded-full inline-block', style: { backgroundColor: seg.color } }),
                  seg.label,
                ])
              )
          ),
        ]),
      ])
    }
  },
})

// --- Catálogo público (opcional, la calculadora funciona sin él) ---
const laborTaskTypes = ref<{ id: string; name: string }[]>([])

onMounted(async () => {
  try {
    const { data } = await api.get('/quotes/labor-task-types/')
    laborTaskTypes.value = data.data.results
  } catch { /* opcional */ }
})

const materialTypes = [
  { value: 'PLA', label: 'PLA' },
  { value: 'PETG', label: 'PETG' },
  { value: 'ABS', label: 'ABS' },
  { value: 'TPU', label: 'TPU' },
  { value: 'RESIN', label: 'Resina' },
  { value: 'OTHER', label: 'Otro' },
]

const platforms = [
  { value: 'NONE', label: 'Ninguna', commission: 0 },
  { value: 'ETSY', label: 'Etsy (~6.5%)', commission: 6.5 },
  { value: 'MERCADOLIBRE', label: 'MercadoLibre (~13%)', commission: 13 },
  { value: 'AMAZON', label: 'Amazon Handmade (~15%)', commission: 15 },
  { value: 'OTHER', label: 'Otra plataforma', commission: 0 },
]

// --- Nada precargado: todos los campos inician vacíos/desactivados ---
const showStl = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)
const dragging = ref(false)
const stlLoading = ref(false)
const stlError = ref('')
const stlAppliedNote = ref('')

const materialType = ref('')
const weightGrams = ref('')
const spoolPrice = ref('')
const spoolGrams = ref('')
const multicolor = ref(false)

const chargeDesign = ref(false)
const designCostInput = ref('')

const laborHourlyRate = ref('')
const laborUnit = ref<'min' | 'hrs'>('min')
const laborMinutes = ref<Record<string, string>>({})
const extraWorkers = ref<{ name: string; hourly_rate: string; minutes: string }[]>([])

const printDays = ref('')
const printHrs = ref('')
const printMins = ref('')
const electricityRate = ref('')
const printerPowerWatts = ref('')
const postalCode = ref('')
const cfeLoading = ref(false)
const cfeError = ref('')
const cfeResult = ref<{ postal_code: string; tariff_zone: string; rate_kwh: string; zone_description: string } | null>(null)

const printerCost = ref('')
const printerLifetimeHours = ref('')

const monthlyFixedCosts = ref('')
const piecesPerMonth = ref('')

const packagingCost = ref('')
const shippingCostInput = ref('')
const whoPaysShipping = ref<'none' | 'business' | 'customer'>('none')

const otherCosts = ref<{ name: string; amount: string }[]>([])
const newOtherCostName = ref('')
const newOtherCostAmount = ref('')

const taxPercentage = ref('')
const platform = ref('NONE')
const customPlatformCommission = ref('')

const marginPercentage = ref(0)
const quantity = ref(1)
const projectName = ref('')
const pdfLoading = ref(false)
const pdfError = ref('')

// --- Cálculos en vivo ---
const materialCost = computed(() => {
  const grams = Number(weightGrams.value) || 0
  const price = Number(spoolPrice.value) || 0
  const spool = Number(spoolGrams.value) || 0
  return spool > 0 ? (grams / spool) * price : 0
})

const designCost = computed(() => (chargeDesign.value ? Number(designCostInput.value) || 0 : 0))

function toMinutes(value: string): number {
  const n = Number(value)
  if (!n || n <= 0) return 0
  return laborUnit.value === 'hrs' ? n * 60 : n
}
const ownMinutes = computed(() => laborTaskTypes.value.reduce((sum, t) => sum + toMinutes(laborMinutes.value[t.id] ?? ''), 0))
const ownLaborCost = computed(() => (ownMinutes.value / 60) * (Number(laborHourlyRate.value) || 0))
const validExtraWorkers = computed(() => extraWorkers.value.filter((w) => w.name.trim() && toMinutes(w.minutes) > 0 && Number(w.hourly_rate) > 0))
const extraWorkersMinutes = computed(() => validExtraWorkers.value.reduce((sum, w) => sum + toMinutes(w.minutes), 0))
const extraWorkersCost = computed(() => validExtraWorkers.value.reduce((sum, w) => sum + (toMinutes(w.minutes) / 60) * Number(w.hourly_rate), 0))
const laborTotalCost = computed(() => ownLaborCost.value + extraWorkersCost.value)

const printTimeHours = computed(() => {
  const days = Number(printDays.value) || 0
  const hrs = Number(printHrs.value) || 0
  const mins = Number(printMins.value) || 0
  return days * 24 + hrs + mins / 60
})

const energyKwh = computed(() => ((Number(printTimeHours.value) || 0) * (Number(printerPowerWatts.value) || 0)) / 1000)
const energyCost = computed(() => energyKwh.value * (Number(electricityRate.value) || 0))

const depreciationCostPerHour = computed(() => {
  const cost = Number(printerCost.value) || 0
  const life = Number(printerLifetimeHours.value) || 0
  return life > 0 ? cost / life : 0
})
const depreciationCost = computed(() => depreciationCostPerHour.value * (Number(printTimeHours.value) || 0))

const fixedCostPerPiece = computed(() => {
  const monthly = Number(monthlyFixedCosts.value) || 0
  const pieces = Number(piecesPerMonth.value) || 0
  return pieces > 0 ? monthly / pieces : 0
})

const shippingCardTotal = computed(() => {
  const box = Number(packagingCost.value) || 0
  const shipping = Number(shippingCostInput.value) || 0
  return box + (whoPaysShipping.value === 'customer' ? 0 : shipping)
})
const passthroughShipping = computed(() => (whoPaysShipping.value === 'customer' ? Number(shippingCostInput.value) || 0 : 0))

const otherCostsTotal = computed(() => otherCosts.value.reduce((sum, c) => sum + (Number(c.amount) || 0), 0))

const platformCommissionPercent = computed(() => {
  if (platform.value === 'OTHER') return Number(customPlatformCommission.value) || 0
  return platforms.find((p) => p.value === platform.value)?.commission ?? 0
})

const subtotal = computed(
  () =>
    materialCost.value +
    designCost.value +
    laborTotalCost.value +
    energyCost.value +
    depreciationCost.value +
    fixedCostPerPiece.value +
    shippingCardTotal.value +
    otherCostsTotal.value
)
const marginAmount = computed(() => subtotal.value * (marginPercentage.value / 100))
const priceBase = computed(() => subtotal.value + marginAmount.value + passthroughShipping.value)
const taxAmount = computed(() => priceBase.value * ((Number(taxPercentage.value) || 0) / 100))
const clientTotalPerPiece = computed(() => priceBase.value + taxAmount.value)
const platformCommissionAmount = computed(() => clientTotalPerPiece.value * (platformCommissionPercent.value / 100))
const profitPerPiece = computed(() => marginAmount.value - platformCommissionAmount.value)
const clientTotalBatch = computed(() => clientTotalPerPiece.value * quantity.value)
const profitBatch = computed(() => profitPerPiece.value * quantity.value)

const donutSegments = computed(() => [
  { label: 'Material', value: materialCost.value, color: '#F25912' },
  { label: 'Mano de obra', value: laborTotalCost.value, color: '#5C3E94' },
  { label: 'Electricidad', value: energyCost.value, color: '#D0D0D0' },
  { label: 'Depreciación', value: depreciationCost.value, color: '#8B5CF6' },
  { label: 'Empaque y envío', value: shippingCardTotal.value, color: '#F2A912' },
  { label: 'Otros', value: designCost.value + fixedCostPerPiece.value + otherCostsTotal.value, color: '#4ADE80' },
])

function addOtherCost() {
  if (!newOtherCostName.value.trim() || !newOtherCostAmount.value) return
  otherCosts.value.push({ name: newOtherCostName.value.trim(), amount: newOtherCostAmount.value })
  newOtherCostName.value = ''
  newOtherCostAmount.value = ''
}

async function handleCfeLookup() {
  if (!postalCode.value || postalCode.value.length !== 5) {
    cfeError.value = 'Ingresa un CP de 5 dígitos.'
    return
  }
  cfeLoading.value = true
  cfeError.value = ''
  cfeResult.value = null
  try {
    const { data } = await api.get('/quotes/electricity-rate-lookup/', { params: { postal_code: postalCode.value } })
    cfeResult.value = data.data
    electricityRate.value = data.data.rate_kwh
  } catch (err: any) {
    cfeError.value = err.response?.data?.message ?? 'No se encontró información para ese CP.'
  } finally {
    cfeLoading.value = false
  }
}

function handleDrop(e: DragEvent) {
  dragging.value = false
  const file = e.dataTransfer?.files[0]
  if (file) uploadStl(file)
}
function handleFileSelected(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (file) uploadStl(file)
  if (fileInput.value) fileInput.value.value = ''
}
async function uploadStl(file: File) {
  stlError.value = ''
  stlAppliedNote.value = ''
  if (!file.name.toLowerCase().endsWith('.stl')) {
    stlError.value = 'Solo se aceptan archivos STL.'
    return
  }
  if (file.size > 8 * 1024 * 1024) {
    stlError.value = 'El archivo no puede superar los 8 MB.'
    return
  }
  stlLoading.value = true
  try {
    const formData = new FormData()
    formData.append('file', file)
    const { data } = await api.post('/quotes/estimate/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    weightGrams.value = data.data.weight_grams
    const totalHours = Number(data.data.print_time_hours) || 0
    printDays.value = String(Math.floor(totalHours / 24))
    printHrs.value = String(Math.floor(totalHours % 24))
    printMins.value = String(Math.round((totalHours % 1) * 60))
    stlAppliedNote.value = `Peso y tiempo autocompletados: ${data.data.weight_grams}g, ${data.data.print_time_hours}h`
  } catch (err: any) {
    stlError.value = err.response?.data?.message ?? 'Error al analizar el archivo.'
  } finally {
    stlLoading.value = false
  }
}

const shippingNote = computed(() =>
  whoPaysShipping.value === 'none'
    ? 'Sin envío (entrega en persona)'
    : whoPaysShipping.value === 'customer'
      ? 'El cliente lo paga aparte'
      : 'Incluido en el precio'
)

async function downloadPdf() {
  pdfError.value = ''
  pdfLoading.value = true
  try {
    const lines = [
      { label: 'Costo de material', amount: materialCost.value },
      { label: 'Costo de diseño', amount: designCost.value },
      { label: 'Mano de obra', amount: laborTotalCost.value },
      { label: 'Electricidad', amount: energyCost.value },
      { label: 'Depreciación', amount: depreciationCost.value },
      { label: 'Alquiler y gastos', amount: fixedCostPerPiece.value },
      { label: 'Empaque y envío', amount: shippingCardTotal.value },
      { label: 'Otros costos', amount: otherCostsTotal.value },
    ]
      .filter((line) => line.amount > 0)
      // Los montos son resultado de divisiones (ej. costo/carrete × gramos) y
      // casi nunca caen en exactamente 2 decimales — el backend solo acepta
      // hasta 2, así que se redondean aquí antes de enviarlos.
      .map((line) => ({ label: line.label, amount: line.amount.toFixed(2) }))

    const response = await api.post(
      '/quotes/estimate/pdf/',
      {
        project_name: projectName.value,
        quantity: quantity.value,
        lines,
        subtotal: subtotal.value.toFixed(2),
        margin_percentage: marginPercentage.value,
        margin_amount: marginAmount.value.toFixed(2),
        tax_percentage: (Number(taxPercentage.value) || 0).toFixed(2),
        tax_amount: taxAmount.value.toFixed(2),
        shipping_note: shippingNote.value,
        client_total_per_piece: clientTotalPerPiece.value.toFixed(2),
        client_total_batch: clientTotalBatch.value.toFixed(2),
      },
      { responseType: 'blob' }
    )
    const url = URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `cotizacion-${(projectName.value || 'expres').trim().toLowerCase().replace(/[^a-z0-9]+/g, '-') || 'expres'}.pdf`
    link.click()
    URL.revokeObjectURL(url)
  } catch {
    pdfError.value = 'No se pudo generar el PDF. Intenta de nuevo.'
  } finally {
    pdfLoading.value = false
  }
}
</script>

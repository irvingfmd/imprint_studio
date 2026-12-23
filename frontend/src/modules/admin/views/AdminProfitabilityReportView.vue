<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="mb-6">
      <h1 class="text-xl font-semibold text-fg">Rentabilidad por impresora</h1>
      <p class="text-line text-sm mt-0.5">Ganancia real de los pedidos entregados por equipo — la misma cuenta del dashboard</p>
    </div>

    <AppAlert v-if="errorMessage" :message="errorMessage" variant="error" class="mb-4" />

    <div v-if="loading" class="space-y-3">
      <div v-for="i in 3" :key="i" class="h-16 bg-surface rounded-xl animate-pulse" />
    </div>

    <div v-else-if="rows.length === 0" class="text-center py-16">
      <IconChart class="w-10 h-10 mx-auto mb-3 text-line/40" />
      <p class="text-line">Aún no hay pedidos entregados para reportar.</p>
    </div>

    <div v-else class="overflow-x-auto">
      <table class="w-full text-sm">
        <thead>
          <tr class="text-left text-line/70 border-b border-line/20">
            <th class="py-2 pr-4 font-medium"><span class="inline-flex items-center gap-1">Impresora <InfoTooltip text="Con qué impresora se cotizó el trabajo." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Pedidos <InfoTooltip text="Cuántos pedidos entregados se imprimieron en esa impresora." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Ingreso sin IVA <InfoTooltip text="Lo que cobraste, ya con descuentos y sin el IVA (ese no es tuyo)." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Material <InfoTooltip text="Lo que te costó el filamento." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Energía <InfoTooltip text="Lo que te costó la luz de la impresora." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Mano de obra <InfoTooltip text="Lo que vale tu tiempo (y el de quien te ayudó)." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Depreciación <InfoTooltip text="El desgaste de la impresora según su costo y vida útil." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Ganancia real <InfoTooltip text="Ingreso sin IVA menos todos los costos de la cotización." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Por hora <InfoTooltip :text="`Ganancia real entre horas de impresora. Mínimo sano: ${formatMXN(MIN_PROFIT_PER_HOUR)}/h.`" /></span></th>
            <th class="py-2 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Margen <InfoTooltip text="Qué porcentaje del ingreso fue ganancia." /></span></th>
          </tr>
        </thead>
        <tbody class="divide-y divide-line/10">
          <tr v-for="row in rows" :key="row.printer_id ?? 'none'">
            <td class="py-3 pr-4 text-fg">{{ row.printer_name }}</td>
            <td class="py-3 pr-4 text-right text-line">{{ row.quotes_count }}</td>
            <td class="py-3 pr-4 text-right text-line">{{ formatMXN(row.total_revenue) }}</td>
            <td class="py-3 pr-4 text-right text-line">{{ formatMXN(row.total_material_cost) }}</td>
            <td class="py-3 pr-4 text-right text-line">{{ formatMXN(row.total_energy_cost) }}</td>
            <td class="py-3 pr-4 text-right text-line">{{ formatMXN(row.total_labor_cost) }}</td>
            <td class="py-3 pr-4 text-right text-line">{{ formatMXN(row.total_depreciation_cost) }}</td>
            <td class="py-3 pr-4 text-right text-success font-medium">{{ formatMXN(row.total_profit) }}</td>
            <td class="py-3 pr-4 text-right font-medium" :class="row.profit_per_hour === null ? 'text-line/70' : Number(row.profit_per_hour) >= MIN_PROFIT_PER_HOUR ? 'text-success' : 'text-danger'">
              {{ row.profit_per_hour === null ? '—' : `${formatMXN(row.profit_per_hour)}/h` }}
            </td>
            <td class="py-3 text-right text-fg font-medium">{{ row.margin_percentage }}%</td>
          </tr>
        </tbody>
      </table>
    </div>

    <p class="text-xs text-line/70 mt-4">
      Solo cuenta pedidos entregados. Las ventas de piezas en existencia no se ven aquí porque no guardan impresora; sí suman en el dashboard. "Por material" no está disponible: el catálogo de
      materiales no está vinculado a los pedidos, el costeo usa la tarifa configurada en Configuración.
    </p>
  </div>
</template>

<script setup lang="ts">
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { ref, onMounted } from 'vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import { IconChart } from '@/components/ui/icons'
import { getProfitabilityReport, type ProfitabilityRow } from '../services/adminService'
import { formatMXN } from '@/utils/formatters'
import { MIN_PROFIT_PER_HOUR } from '@/utils/pricingRules'
import { extractErrorMessage } from '@/utils/errors'

const rows = ref<ProfitabilityRow[]>([])
const loading = ref(true)
const errorMessage = ref('')

onMounted(async () => {
  try {
    rows.value = await getProfitabilityReport()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al cargar el reporte')
  } finally {
    loading.value = false
  }
})
</script>

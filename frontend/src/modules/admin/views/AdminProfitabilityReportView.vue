<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="mb-6">
      <h1 class="text-xl font-semibold text-fg">Rentabilidad por impresora</h1>
      <p class="text-line text-sm mt-0.5">Suma de cotizaciones aceptadas — ingreso, costos y margen real por equipo</p>
    </div>

    <AppAlert v-if="errorMessage" :message="errorMessage" variant="error" class="mb-4" />

    <div v-if="loading" class="space-y-3">
      <div v-for="i in 3" :key="i" class="h-16 bg-surface rounded-xl animate-pulse" />
    </div>

    <div v-else-if="rows.length === 0" class="text-center py-16">
      <IconChart class="w-10 h-10 mx-auto mb-3 text-line/40" />
      <p class="text-line">Aún no hay cotizaciones aceptadas para reportar.</p>
    </div>

    <div v-else class="overflow-x-auto">
      <table class="w-full text-sm">
        <thead>
          <tr class="text-left text-line/70 border-b border-line/20">
            <th class="py-2 pr-4 font-medium"><span class="inline-flex items-center gap-1">Impresora <InfoTooltip text="Con qué impresora se cotizó el trabajo." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Cotizaciones <InfoTooltip text="Cuántas cotizaciones aceptadas usaron esa impresora." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Ingreso <InfoTooltip text="Lo que cobraste en total con esas cotizaciones." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Material <InfoTooltip text="Lo que te costó el filamento." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Energía <InfoTooltip text="Lo que te costó la luz de la impresora." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Mano de obra <InfoTooltip text="Lo que vale tu tiempo (y el de quien te ayudó)." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Depreciación <InfoTooltip text="El desgaste de la impresora según su costo y vida útil." /></span></th>
            <th class="py-2 pr-4 font-medium text-right"><span class="inline-flex items-center gap-1 justify-end">Ganancia <InfoTooltip text="Lo que te quedó después de los costos." /></span></th>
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
            <td class="py-3 text-right text-fg font-medium">{{ row.margin_percentage }}%</td>
          </tr>
        </tbody>
      </table>
    </div>

    <p class="text-xs text-line/70 mt-4">
      Solo cuenta cotizaciones aceptadas (ingreso real). "Por material" no está disponible: el catálogo de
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

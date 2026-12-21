<template>
  <div class="p-6">
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-xl font-semibold text-fg">Producción</h1>
        <p class="text-line text-sm mt-0.5">Vista de pedidos en producción</p>
      </div>
      <span class="text-xs text-line/70">Auto-refresh cada 60s</span>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
      <div v-for="col in columns" :key="col.status" class="flex flex-col min-h-[120px] lg:min-h-[300px]">
        <!-- Header -->
        <div class="flex items-center justify-between px-3 py-2 rounded-t-xl" :class="col.headerClass">
          <span class="inline-flex items-center gap-1 text-sm font-medium">{{ col.label }} <InfoTooltip :text="col.help" /></span>
          <span class="text-xs px-1.5 py-0.5 rounded-full bg-black/20">
            {{ col.loading ? '…' : col.orders.length }}
          </span>
        </div>

        <!-- Contenido -->
        <div class="flex-1 bg-surface/40 border border-line/20 border-t-0 rounded-b-xl p-2 space-y-2 overflow-y-auto max-h-[70vh]">
          <!-- Skeleton -->
          <template v-if="col.loading">
            <div v-for="i in 3" :key="i" class="h-20 bg-surface rounded-lg animate-pulse" />
          </template>

          <!-- Vacío -->
          <p v-else-if="col.orders.length === 0" class="text-center text-line/70 text-xs py-8">
            Sin pedidos
          </p>

          <!-- Tarjetas -->
          <RouterLink
            v-else
            v-for="order in col.orders"
            :key="order.id"
            :to="`/admin/orders/${order.id}`"
            class="block bg-surface border border-line/20 rounded-lg px-3 py-2.5 hover:border-line/40 transition-colors cursor-pointer"
          >
            <p class="text-sm text-fg font-medium truncate">{{ order.title }}</p>
            <div class="flex items-center gap-2 mt-1.5">
              <span :class="['text-[10px] px-1.5 py-0.5 rounded font-medium', priorityClass(order.priority)]">
                {{ PRIORITY_LABELS[order.priority] }}
              </span>
              <span class="text-[10px] text-line/70 font-mono">{{ order.customer_phone }}</span>
            </div>
            <p class="text-[10px] text-line/70 mt-1">{{ formatDateTime(order.created_at) }}</p>
          </RouterLink>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { reactive, onMounted, onUnmounted } from 'vue'
import { RouterLink } from 'vue-router'
import { listAdminOrders } from '../services/adminService'
import { formatDateTime, PRIORITY_LABELS } from '@/utils/formatters'
import type { AdminOrderSummary } from '@/types'

interface KanbanColumn {
  status: string
  help: string
  label: string
  headerClass: string
  orders: AdminOrderSummary[]
  loading: boolean
}

const columns = reactive<KanbanColumn[]>([
  { status: 'DEPOSIT_PAID', help: 'Ya pagaron el anticipo (o todo): listos para empezar a imprimir.', label: 'Depósito pagado', headerClass: 'bg-brand/10 text-brand', orders: [], loading: true },
  { status: 'PRINTING', help: 'Se están imprimiendo ahora.', label: 'En impresión', headerClass: 'bg-yellow-100 text-yellow-700', orders: [], loading: true },
  { status: 'POST_PROCESSING', help: 'Ya impresos; falta quitar soportes, lijar, pintar o armar.', label: 'Post-procesado', headerClass: 'bg-purple-100 text-purple-700', orders: [], loading: true },
  { status: 'READY', help: 'Terminados: falta entregar o enviar (y cobrar el saldo si quedó pendiente).', label: 'Listo', headerClass: 'bg-green-100 text-green-700', orders: [], loading: true },
])

function priorityClass(priority: string): string {
  return ({
    NORMAL: 'bg-line/10 text-line',
    URGENT: 'bg-amber-100 text-amber-700',
    EXPRESS: 'bg-red-100 text-red-700',
  } as Record<string, string>)[priority] ?? 'bg-line/10 text-line'
}

async function loadAll() {
  await Promise.all(columns.map(async (col) => {
    try {
      const res = await listAdminOrders({ status: col.status, page_size: '50' })
      col.orders = res.results
    } catch {
      col.orders = []
    } finally {
      col.loading = false
    }
  }))
}

let intervalId: ReturnType<typeof setInterval> | null = null

onMounted(() => {
  loadAll()
  intervalId = setInterval(loadAll, 60_000)
})

onUnmounted(() => {
  if (intervalId) clearInterval(intervalId)
})
</script>

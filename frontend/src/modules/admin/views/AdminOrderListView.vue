<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="flex flex-wrap items-center justify-between gap-3 mb-6">
      <div>
        <h1 class="text-xl font-semibold text-fg">Pedidos</h1>
        <p class="text-line text-sm mt-0.5">Gestión de todos los pedidos</p>
      </div>
      <div class="flex gap-2">
        <button
          @click="handleExportCSV"
          class="px-4 py-2 rounded-lg bg-line/10 text-fg text-sm font-medium hover:bg-line/20 transition-colors"
        >
          Exportar CSV
        </button>
        <InfoTooltip class="self-center" text="Descarga la lista de pedidos (con el filtro de estado elegido) como archivo para abrir en Excel." />
        <RouterLink to="/admin/orders/new" class="px-4 py-2 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors">
          + Nuevo pedido
        </RouterLink>
      </div>
    </div>

    <!-- Filtros -->
    <div class="flex items-center justify-between gap-2 mb-4 flex-wrap">
      <div class="flex gap-2 flex-wrap items-center">
        <InfoTooltip text="Muestra solo los pedidos en ese estado. 'Todos' los muestra todos." />
        <button
          v-for="opt in statusFilters"
          :key="opt.value"
          :class="[
            'px-3 py-1.5 rounded-lg text-xs font-medium transition-colors',
            activeFilter === opt.value
              ? 'bg-brand text-accent-ink'
              : 'bg-surface text-line hover:text-fg border border-line/20',
          ]"
          @click="setFilter(opt.value)"
        >
          {{ opt.label }}
        </button>
      </div>
      <label v-if="orders.length > 0" class="flex items-center gap-2 text-xs text-line cursor-pointer select-none">
        <input type="checkbox" :checked="allSelected" @change="toggleSelectAll" class="rounded border-line/30 bg-surface text-brand" />
        Seleccionar todos en esta página
        <InfoTooltip text="Marca todos los pedidos de esta página para eliminarlos juntos. Los que tengan pagos confirmados no se pueden eliminar." />
      </label>
    </div>

    <!-- Barra de selección múltiple -->
    <div v-if="selectedIds.size > 0" class="flex items-center justify-between gap-2 mb-4 bg-surface border border-line/20 rounded-xl px-4 py-2.5">
      <p class="text-sm text-fg">{{ selectedIds.size }} seleccionado{{ selectedIds.size === 1 ? '' : 's' }}</p>
      <div class="flex gap-2">
        <AppButton size="sm" variant="ghost" @click="selectedIds.clear()">Cancelar selección</AppButton>
        <AppButton size="sm" variant="danger" @click="showBulkDeleteModal = true">Eliminar seleccionados</AppButton>
      </div>
    </div>

    <div v-if="loading" class="space-y-3">
      <div v-for="i in 5" :key="i" class="h-16 bg-surface rounded-xl animate-pulse" />
    </div>

    <div v-else-if="orders.length === 0" class="text-center py-16">
      <IconArchiveBox class="w-10 h-10 mx-auto mb-3 text-line/40" />
      <p class="text-line">No hay pedidos con este filtro</p>
    </div>

    <div v-else class="space-y-2">
      <div
        v-for="order in orders"
        :key="order.id"
        class="flex items-center gap-3 bg-surface border border-line/20 rounded-xl px-4 py-3 hover:border-line/30 transition-colors group"
      >
        <label class="shrink-0 cursor-pointer" @click.stop>
          <input
            type="checkbox"
            :checked="selectedIds.has(order.id)"
            @change="toggleSelect(order.id)"
            class="rounded border-line/30 bg-surface text-brand"
            :aria-label="`Seleccionar pedido ${order.title}`"
          />
        </label>
        <RouterLink :to="`/admin/orders/${order.id}`" class="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4 flex-1 min-w-0">
          <div class="flex-1 min-w-0">
            <p class="text-fg text-sm font-medium group-hover:text-brand truncate">{{ order.title }}</p>
            <div class="flex flex-wrap items-center gap-x-2 mt-0.5">
              <p class="text-line/70 text-xs">{{ formatDateTime(order.created_at) }}</p>
              <span v-if="order.customer_phone" class="text-line/70 text-xs">·</span>
              <p v-if="order.customer_phone" class="text-line/70 text-xs font-mono">{{ order.customer_phone }}</p>
            </div>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            <span :class="['text-xs px-2 py-0.5 rounded font-medium', priorityClass(order.priority)]">
              {{ PRIORITY_LABELS[order.priority] }}
            </span>
            <StatusBadge :status="order.status" />
            <svg class="w-4 h-4 text-line/70 group-hover:text-line transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
            </svg>
          </div>
        </RouterLink>
      </div>
    </div>

    <!-- Paginación -->
    <div v-if="totalPages > 1" class="flex items-center justify-between mt-4 text-sm text-line">
      <AppButton size="sm" variant="ghost" :disabled="currentPage <= 1" @click="goToPage(currentPage - 1)">
        ← Anterior
      </AppButton>
      <span>Página {{ currentPage }} de {{ totalPages }}</span>
      <AppButton size="sm" variant="ghost" :disabled="currentPage >= totalPages" @click="goToPage(currentPage + 1)">
        Siguiente →
      </AppButton>
    </div>

    <AppAlert :message="errorMessage" class="mt-4" />

    <!-- Modal: eliminar seleccionados -->
    <div
      v-if="showBulkDeleteModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="bulk-delete-modal-title"
      @keydown.esc="showBulkDeleteModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 id="bulk-delete-modal-title" class="text-lg font-semibold text-fg mb-2">
          Eliminar {{ selectedIds.size }} pedido{{ selectedIds.size === 1 ? '' : 's' }}
        </h2>
        <p class="text-xs text-line/70 mb-3">
          Dejarán de aparecer en cualquier lista o reporte — úsalo para limpiar pedidos de prueba o
          creados por error. Los que ya tengan un pago confirmado no se eliminarán, se te avisará
          cuáles y por qué.
        </p>
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showBulkDeleteModal = false">Volver</AppButton>
          <AppButton variant="danger" class="flex-1" :loading="bulkDeleting" @click="handleBulkDelete">Eliminar</AppButton>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { ref, computed, onMounted, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AppAlert from '@/components/ui/AppAlert.vue'
import AppButton from '@/components/ui/AppButton.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { IconArchiveBox } from '@/components/ui/icons'
import { listAdminOrders, exportOrdersCSV, bulkDeleteOrdersAdmin } from '../services/adminService'
import { formatDateTime, PRIORITY_LABELS } from '@/utils/formatters'
import { useToast } from '@/composables/useToast'
import { extractErrorMessage } from '@/utils/errors'
import type { AdminOrderSummary } from '@/types'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const orders = ref<AdminOrderSummary[]>([])
const loading = ref(true)
const errorMessage = ref('')
const activeFilter = ref(String(route.query.status ?? ''))
const currentPage = ref(1)
const totalPages = ref(1)
const PAGE_SIZE = 20

const selectedIds = ref<Set<string>>(new Set())
const showBulkDeleteModal = ref(false)
const bulkDeleting = ref(false)
const allSelected = computed(() => orders.value.length > 0 && orders.value.every((o) => selectedIds.value.has(o.id)))

function toggleSelect(orderId: string) {
  if (selectedIds.value.has(orderId)) selectedIds.value.delete(orderId)
  else selectedIds.value.add(orderId)
  // Un Set mutado in-place no dispara reactividad — se reasigna para que Vue lo detecte.
  selectedIds.value = new Set(selectedIds.value)
}

function toggleSelectAll() {
  if (allSelected.value) {
    selectedIds.value = new Set()
  } else {
    selectedIds.value = new Set(orders.value.map((o) => o.id))
  }
}

const statusFilters = [
  { value: '', label: 'Todos' },
  { value: 'RECEIVED', label: 'Recibidos' },
  { value: 'PENDING_ANALYSIS', label: 'Por analizar' },
  { value: 'QUOTED', label: 'Cotizados' },
  { value: 'PENDING_DEPOSIT', label: 'Anticipo pendiente' },
  { value: 'PRINTING', label: 'En impresión' },
  { value: 'READY', label: 'Listos' },
  { value: 'DELIVERED', label: 'Entregados' },
  { value: 'CANCELLED', label: 'Cancelados' },
]

function priorityClass(priority: string) {
  return {
    NORMAL: 'bg-line/10 text-line',
    URGENT: 'bg-amber-100 text-amber-700',
    EXPRESS: 'bg-red-100 text-red-700',
  }[priority] ?? 'bg-line/10 text-line'
}

function setFilter(value: string) {
  activeFilter.value = value
  router.replace({ query: value ? { status: value } : {} })
}

async function loadOrders(page = 1) {
  loading.value = true
  errorMessage.value = ''
  try {
    const params: Record<string, string> = {
      page: String(page),
      page_size: String(PAGE_SIZE),
    }
    if (activeFilter.value) params.status = activeFilter.value
    const result = await listAdminOrders(params)
    orders.value = result.results
    totalPages.value = result.num_pages ?? 1
    currentPage.value = page
    selectedIds.value = new Set()
  } catch {
    errorMessage.value = 'Error al cargar los pedidos'
  } finally {
    loading.value = false
  }
}

async function goToPage(page: number) {
  await loadOrders(page)
}

async function handleBulkDelete() {
  bulkDeleting.value = true
  errorMessage.value = ''
  try {
    const result = await bulkDeleteOrdersAdmin(Array.from(selectedIds.value))
    showBulkDeleteModal.value = false
    if (result.failed.length === 0) {
      toast.show(`${result.deleted.length} pedido${result.deleted.length === 1 ? '' : 's'} eliminado${result.deleted.length === 1 ? '' : 's'}.`, 'info')
    } else {
      const reasons = result.failed.map((f) => f.reason).join(' ')
      toast.show(
        `${result.deleted.length} eliminado${result.deleted.length === 1 ? '' : 's'}, ${result.failed.length} no se pudo${result.failed.length === 1 ? '' : 'ieron'} eliminar: ${reasons}`,
        'error',
      )
    }
    await loadOrders(currentPage.value)
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al eliminar los pedidos seleccionados')
    showBulkDeleteModal.value = false
  } finally {
    bulkDeleting.value = false
  }
}

async function handleExportCSV() {
  const params: Record<string, string> = {}
  if (activeFilter.value) params.status = activeFilter.value
  try {
    await exportOrdersCSV(params)
  } catch {
    errorMessage.value = 'Error al exportar CSV'
  }
}

watch(activeFilter, () => loadOrders(1))
onMounted(() => loadOrders(1))
</script>

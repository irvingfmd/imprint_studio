<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-xl font-semibold text-fg">Pagos</h1>
        <p class="text-line text-sm mt-0.5">Confirmación y gestión de pagos</p>
      </div>
      <div class="flex items-center gap-2">
      <button
        @click="handleExportCSV"
        class="px-4 py-2 rounded-lg bg-line/10 text-fg text-sm font-medium hover:bg-line/20 transition-colors"
      >
        Exportar CSV
      </button>
      <InfoTooltip text="Descarga la lista de pagos (con el filtro elegido) como archivo para abrir en Excel." />
      </div>
    </div>

    <!-- Filtro por estado -->
    <div class="flex flex-wrap items-center gap-2 mb-4">
      <InfoTooltip text="Pendientes: el cliente ya pagó y falta que revises y confirmes. Confirmados: ya los aceptaste. Rechazados: el comprobante no cuadró." />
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

    <div v-if="loading" class="space-y-3">
      <div v-for="i in 5" :key="i" class="h-20 bg-surface rounded-xl animate-pulse" />
    </div>

    <div v-else-if="payments.length === 0" class="text-center py-16">
      <IconCreditCard class="w-10 h-10 mx-auto mb-3 text-line/40" />
      <p class="text-line">No hay pagos con este filtro</p>
    </div>

    <div v-else class="space-y-3">
      <AppCard v-for="payment in payments" :key="payment.id">
        <div class="flex items-start justify-between gap-4">
          <div>
            <div class="flex items-center gap-2 mb-1">
              <span class="text-fg font-medium text-sm">{{ PAYMENT_TYPE_LABELS[payment.payment_type] }}</span>
              <StatusBadge :status="payment.payment_status" type="payment" />
            </div>
            <p class="text-2xl font-semibold text-fg">{{ formatMXN(payment.amount) }}</p>
            <p class="text-line/70 text-xs mt-1">{{ formatDateTime(payment.created_at) }}</p>
            <p v-if="payment.notes" class="text-line text-xs mt-1">{{ payment.notes }}</p>
          </div>
          <div v-if="payment.payment_status === 'PENDING'" class="flex flex-col gap-2">
            <AppButton size="sm" class="gap-1" :loading="confirming === payment.id" @click="handleConfirm(payment.id)">
              <IconCheck class="w-4 h-4" /> Confirmar
            </AppButton>
            <AppButton size="sm" variant="danger" class="gap-1" :loading="rejecting === payment.id" @click="openRejectModal(payment.id)">
              <IconXMark class="w-4 h-4" /> Rechazar
            </AppButton>
          </div>
        </div>
        <p v-if="payment.proof_file_url" class="mt-2 text-xs text-brand">
          <a :href="payment.proof_file_url" target="_blank">Ver comprobante →</a>
        </p>
      </AppCard>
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

    <!-- Modal: rechazar pago -->
    <div
      v-if="showRejectModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="reject-payment-modal-title"
      @keydown.esc="showRejectModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 id="reject-payment-modal-title" class="text-lg font-semibold text-fg mb-3">Rechazar pago</h2>
        <AppInput v-model="rejectReason" label="Motivo" placeholder="¿Por qué se rechaza?" tooltip="Por qué no aceptas el comprobante (monto distinto, no llegó la transferencia…). Al cliente se le pide otro por WhatsApp." />
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showRejectModal = false">Cancelar</AppButton>
          <AppButton variant="danger" class="flex-1" :loading="rejecting !== null" @click="handleReject">Rechazar</AppButton>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { ref, onMounted, watch } from 'vue'
import AppCard from '@/components/ui/AppCard.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { IconCreditCard, IconCheck, IconXMark } from '@/components/ui/icons'
import { listAdminPayments, confirmPayment, rejectPayment, exportPaymentsCSV } from '../services/adminService'
import { formatMXN, formatDateTime, PAYMENT_TYPE_LABELS } from '@/utils/formatters'
import { useToast } from '@/composables/useToast'
import { extractErrorMessage } from '@/utils/errors'
import type { Payment } from '@/types'

const toast = useToast()

const payments = ref<Payment[]>([])
const loading = ref(true)
const errorMessage = ref('')
const activeFilter = ref('PENDING')
const confirming = ref<string | null>(null)
const rejecting = ref<string | null>(null)
const showRejectModal = ref(false)
const rejectReason = ref('')
const rejectTargetId = ref<string | null>(null)
const currentPage = ref(1)
const totalPages = ref(1)
const PAGE_SIZE = 20

const statusFilters = [
  { value: 'PENDING', label: 'Pendientes' },
  { value: 'CONFIRMED', label: 'Confirmados' },
  { value: 'REJECTED', label: 'Rechazados' },
  { value: '', label: 'Todos' },
]

function setFilter(value: string) {
  activeFilter.value = value
}

async function loadPayments(page = 1) {
  loading.value = true
  errorMessage.value = ''
  try {
    const params: Record<string, string> = {
      page: String(page),
      page_size: String(PAGE_SIZE),
    }
    if (activeFilter.value) params.payment_status = activeFilter.value
    const result = await listAdminPayments(params)
    payments.value = result.results
    totalPages.value = result.num_pages ?? 1
    currentPage.value = page
  } catch {
    errorMessage.value = 'Error al cargar los pagos'
  } finally {
    loading.value = false
  }
}

async function goToPage(page: number) {
  await loadPayments(page)
}

async function handleConfirm(paymentId: string) {
  if (confirming.value) return
  confirming.value = paymentId
  try {
    await confirmPayment(paymentId)
    toast.show('Pago confirmado correctamente.')
    await loadPayments(currentPage.value)
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al confirmar')
  } finally {
    confirming.value = null
  }
}

function openRejectModal(paymentId: string) {
  rejectTargetId.value = paymentId
  rejectReason.value = ''
  showRejectModal.value = true
}

async function handleReject() {
  if (!rejectTargetId.value) return
  rejecting.value = rejectTargetId.value
  try {
    await rejectPayment(rejectTargetId.value, rejectReason.value)
    showRejectModal.value = false
    toast.show('Pago rechazado.', 'info')
    await loadPayments(currentPage.value)
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al rechazar')
  } finally {
    rejecting.value = null
  }
}

async function handleExportCSV() {
  const params: Record<string, string> = {}
  if (activeFilter.value) params.status = activeFilter.value
  try {
    await exportPaymentsCSV(params)
  } catch {
    errorMessage.value = 'Error al exportar CSV'
  }
}

watch(activeFilter, () => loadPayments(1))
onMounted(() => loadPayments(1))
</script>

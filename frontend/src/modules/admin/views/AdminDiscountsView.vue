<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-xl font-semibold text-fg">Códigos de descuento</h1>
        <p class="text-line text-sm mt-0.5">Programa de lealtad y cupones</p>
      </div>
      <button
        @click="openCreateModal"
        class="px-4 py-2 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors"
      >
        + Nuevo código
      </button>
    </div>

    <label v-if="codes.length > 0" class="flex items-center gap-2 text-xs text-line cursor-pointer select-none mb-2">
      <input type="checkbox" :checked="allSelected" @change="toggleSelectAll" class="rounded border-line/30 bg-surface text-brand" />
      Seleccionar todos
    </label>

    <!-- Barra de selección múltiple -->
    <div v-if="selectedIds.size > 0" class="flex items-center justify-between gap-2 mb-4 bg-surface border border-line/20 rounded-xl px-4 py-2.5">
      <p class="text-sm text-fg">{{ selectedIds.size }} seleccionado{{ selectedIds.size === 1 ? '' : 's' }}</p>
      <div class="flex gap-2">
        <AppButton size="sm" variant="ghost" @click="selectedIds.clear()">Cancelar selección</AppButton>
        <AppButton size="sm" variant="danger" @click="showBulkDeleteModal = true">Eliminar seleccionados</AppButton>
      </div>
    </div>

    <div v-if="loading" class="space-y-3">
      <div v-for="i in 4" :key="i" class="h-16 bg-surface rounded-xl animate-pulse" />
    </div>

    <div v-else-if="codes.length === 0" class="text-center py-16">
      <IconTag class="w-10 h-10 mx-auto mb-3 text-line/40" />
      <p class="text-line">No hay códigos de descuento registrados</p>
    </div>

    <div v-else class="space-y-2">
      <div
        v-for="code in codes"
        :key="code.id"
        class="bg-surface border border-line/20 rounded-xl px-4 py-3 flex flex-wrap items-center gap-x-4 gap-y-2"
      >
        <label class="shrink-0 cursor-pointer">
          <input
            type="checkbox"
            :checked="selectedIds.has(code.id)"
            @change="toggleSelect(code.id)"
            class="rounded border-line/30 bg-surface text-brand"
            :aria-label="`Seleccionar ${code.code}`"
          />
        </label>
        <div class="flex-1 min-w-[12rem]">
          <div class="flex items-center gap-2">
            <span class="text-fg font-mono font-semibold text-sm">{{ code.code }}</span>
            <span
              :class="[
                'px-2 py-0.5 rounded text-xs font-medium',
                STATUS_STYLE[codeStatus(code)],
              ]"
            >
              {{ STATUS_LABEL[codeStatus(code)] }}
            </span>
          </div>
          <p class="text-line text-xs mt-0.5">
            {{ code.discount_type === 'PERCENTAGE' ? `${code.discount_value}%` : `$${code.discount_value} MXN` }}
            <span v-if="Number(code.min_order_amount) > 0" class="text-line/70"> · Min ${{ code.min_order_amount }}</span>
            <span class="text-line/70"> · Usos: {{ code.current_uses }}{{ code.max_uses ? `/${code.max_uses}` : '' }}</span>
            <span v-if="code.valid_until" class="text-line/70"> · Hasta {{ formatDate(code.valid_until) }}</span>
          </p>
        </div>
        <div class="flex gap-1.5 shrink-0">
          <button
            class="px-2 py-1 rounded text-xs bg-line/10 text-line hover:bg-line/20 transition-colors"
            @click="openEditModal(code)"
          >
            Editar
          </button>
          <button
            v-if="code.is_active"
            class="px-2 py-1 rounded text-xs bg-line/10 text-line hover:bg-line/20 transition-colors"
            @click="deactivatingCode = code"
          >
            Desactivar
          </button>
          <button
            v-else
            class="px-2 py-1 rounded text-xs bg-green-100 text-green-700 hover:bg-green-100 transition-colors"
            :disabled="activating"
            @click="handleActivate(code)"
          >
            Activar
          </button>
          <button
            class="px-2 py-1 rounded text-xs bg-red-100 text-red-700 hover:bg-red-100 transition-colors"
            @click="deletingCode = code"
          >
            Eliminar
          </button>
        </div>
      </div>
    </div>

    <AppAlert :message="errorMessage" class="mt-4" />

    <!-- Modal: crear/editar -->
    <div
      v-if="showModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="showModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-md max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-4">{{ editingId ? 'Editar' : 'Nuevo' }} código</h2>
        <div class="space-y-3">
          <div>
            <label class="flex items-center gap-1 text-xs text-line mb-1">Código <InfoTooltip text="La palabra que el cliente te dice para obtener el descuento (ej. NAVIDAD10). El botón la genera al azar." /></label>
            <div class="flex gap-2">
              <input
                v-model="modalForm.code"
                class="flex-1 bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg uppercase focus:outline-none focus:ring-1 focus:ring-brand"
                placeholder="VERANO2026"
              />
              <button
                type="button"
                class="px-3 py-2 bg-line/10 rounded-lg text-xs text-line hover:bg-line/20 transition-colors"
                @click="generateCode"
              >
                Generar
              </button>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label for="admindiscounts-tipo" class="flex items-center gap-1 text-xs text-line mb-1">Tipo <InfoTooltip text="Porcentaje: descuenta un % del total. Monto fijo: descuenta una cantidad en pesos." /></label>
              <select id="admindiscounts-tipo" aria-label="Tipo" v-model="modalForm.discount_type" class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg focus:outline-none focus:ring-1 focus:ring-brand">
                <option value="PERCENTAGE">Porcentaje (%)</option>
                <option value="FIXED_AMOUNT">Monto fijo ($)</option>
              </select>
            </div>
            <AppInput v-model="modalForm.discount_value" :label="modalForm.discount_type === 'PERCENTAGE' ? 'Porcentaje (%)' : 'Monto ($)'" tooltip="Cuánto se descuenta: el % del total o los pesos fijos, según el tipo." type="number" />
          </div>
          <AppInput v-model="modalForm.min_order_amount" label="Monto mínimo de pedido ($)" tooltip="El pedido debe costar al menos esto para que el código aplique. Pon 0 si no hay mínimo." type="number" />
          <AppInput v-model="modalForm.max_uses" label="Máximo de usos (vacío = ilimitado)" tooltip="Cuántas veces en total se puede usar el código. Vacío = sin límite." type="number" />
          <div class="grid grid-cols-2 gap-3">
            <AppInput v-model="modalForm.valid_from" label="Válido desde" tooltip="Desde qué día y hora funciona el código." type="datetime-local" />
            <AppInput v-model="modalForm.valid_until" label="Válido hasta (opcional)" tooltip="Hasta cuándo funciona. Vacío = no vence." type="datetime-local" />
          </div>
          <label class="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" v-model="modalForm.is_active" class="rounded border-line/30 bg-surface text-brand" />
            <span class="text-sm text-line">Activo</span>
          </label>
        </div>
        <div class="flex gap-2 mt-5">
          <AppButton variant="ghost" class="flex-1" @click="showModal = false">Cancelar</AppButton>
          <AppButton class="flex-1" :loading="saving" @click="handleSave">{{ editingId ? 'Guardar' : 'Crear' }}</AppButton>
        </div>
        <p v-if="modalError" class="text-danger text-xs mt-2">{{ modalError }}</p>
      </div>
    </div>

    <!-- Modal: confirmar desactivar -->
    <div
      v-if="deactivatingCode"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="deactivatingCode = null"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-2">Desactivar cupón</h2>
        <p class="text-sm text-line mb-4">
          ¿Desactivar <strong class="text-fg font-mono">{{ deactivatingCode.code }}</strong>? Dejará de poder
          usarse en nuevas cotizaciones, pero puedes reactivarlo cuando quieras desde "Editar".
        </p>
        <div class="flex gap-2">
          <AppButton variant="ghost" class="flex-1" @click="deactivatingCode = null">Cancelar</AppButton>
          <AppButton variant="danger" class="flex-1" :loading="deactivating" @click="handleDeactivate">Desactivar</AppButton>
        </div>
      </div>
    </div>

    <!-- Modal: confirmar eliminar -->
    <div
      v-if="deletingCode"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="deletingCode = null"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-2">Eliminar cupón</h2>
        <p class="text-sm text-line mb-4">
          ¿Eliminar <strong class="text-fg font-mono">{{ deletingCode.code }}</strong> en definitiva? Esta acción no
          se puede deshacer. Si el código ya fue usado en algún pedido, no se podrá eliminar — usa "Desactivar" en
          su lugar.
        </p>
        <p v-if="deleteError" class="text-danger text-xs mb-3">{{ deleteError }}</p>
        <div class="flex gap-2">
          <AppButton variant="ghost" class="flex-1" @click="deletingCode = null">Cancelar</AppButton>
          <AppButton variant="danger" class="flex-1" :loading="deleting" @click="handleDelete">Eliminar</AppButton>
        </div>
      </div>
    </div>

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
          Eliminar {{ selectedIds.size }} código{{ selectedIds.size === 1 ? '' : 's' }}
        </h2>
        <p class="text-xs text-line/70 mb-3">
          Se eliminan en definitiva. Los que ya tengan usos registrados no se eliminarán, se te avisará
          cuáles y por qué — desactívalos en su lugar.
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
import { ref, computed, reactive, onMounted } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import { IconTag } from '@/components/ui/icons'
import {
  listDiscountCodes, createDiscountCode, updateDiscountCode, deleteDiscountCode, setDiscountCodeActive,
  bulkDeleteDiscountCodesAdmin,
} from '../services/adminService'
import type { DiscountCode } from '../services/adminService'
import { formatDate, trimDecimal } from '@/utils/formatters'
import { extractErrorMessage } from '@/utils/errors'
import { useToast } from '@/composables/useToast'

const toast = useToast()

const codes = ref<DiscountCode[]>([])

// Estado real del cupón: además del interruptor, cuenta su vigencia (cupones de temporada)
type CodeStatus = 'active' | 'inactive' | 'expired' | 'scheduled'
const STATUS_LABEL: Record<CodeStatus, string> = { active: 'Activo', inactive: 'Inactivo', expired: 'Vencido', scheduled: 'Programado' }
const STATUS_STYLE: Record<CodeStatus, string> = {
  active: 'bg-green-100 text-green-700',
  inactive: 'bg-line/10 text-line',
  expired: 'bg-red-100 text-red-700',
  scheduled: 'bg-amber-100 text-amber-800',
}
function codeStatus(code: DiscountCode): CodeStatus {
  if (!code.is_active) return 'inactive'
  const now = Date.now()
  if (code.valid_until && new Date(code.valid_until).getTime() < now) return 'expired'
  if (new Date(code.valid_from).getTime() > now) return 'scheduled'
  return 'active'
}
const loading = ref(true)
const errorMessage = ref('')
const showModal = ref(false)
const saving = ref(false)
const modalError = ref('')
const editingId = ref<string | null>(null)
const deactivatingCode = ref<DiscountCode | null>(null)
const deactivating = ref(false)
const activating = ref(false)
const deletingCode = ref<DiscountCode | null>(null)
const deleting = ref(false)
const deleteError = ref('')

const selectedIds = ref<Set<string>>(new Set())
const showBulkDeleteModal = ref(false)
const bulkDeleting = ref(false)
const allSelected = computed(() => codes.value.length > 0 && codes.value.every((c) => selectedIds.value.has(c.id)))

function toggleSelect(codeId: string) {
  if (selectedIds.value.has(codeId)) selectedIds.value.delete(codeId)
  else selectedIds.value.add(codeId)
  // Un Set mutado in-place no dispara reactividad — se reasigna para que Vue lo detecte.
  selectedIds.value = new Set(selectedIds.value)
}

function toggleSelectAll() {
  if (allSelected.value) {
    selectedIds.value = new Set()
  } else {
    selectedIds.value = new Set(codes.value.map((c) => c.id))
  }
}

async function handleBulkDelete() {
  bulkDeleting.value = true
  errorMessage.value = ''
  try {
    const result = await bulkDeleteDiscountCodesAdmin(Array.from(selectedIds.value))
    showBulkDeleteModal.value = false
    selectedIds.value = new Set()
    if (result.failed.length === 0) {
      toast.show(`${result.deleted.length} código${result.deleted.length === 1 ? '' : 's'} eliminado${result.deleted.length === 1 ? '' : 's'}.`, 'info')
    } else {
      const reasons = result.failed.map((f) => f.reason).join(' ')
      toast.show(
        `${result.deleted.length} eliminado${result.deleted.length === 1 ? '' : 's'}, ${result.failed.length} no se pudo${result.failed.length === 1 ? '' : 'ieron'} eliminar: ${reasons}`,
        'error',
      )
    }
    await loadCodes()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al eliminar los códigos seleccionados')
    showBulkDeleteModal.value = false
  } finally {
    bulkDeleting.value = false
  }
}

const modalForm = reactive({
  code: '',
  discount_type: 'PERCENTAGE' as string,
  discount_value: '',
  min_order_amount: '0',
  max_uses: '' as string,
  valid_from: '',
  valid_until: '',
  is_active: true,
})

function resetForm() {
  modalForm.code = ''
  modalForm.discount_type = 'PERCENTAGE'
  modalForm.discount_value = ''
  modalForm.min_order_amount = '0'
  modalForm.max_uses = ''
  modalForm.valid_from = new Date().toISOString().slice(0, 16)
  modalForm.valid_until = ''
  modalForm.is_active = true
  editingId.value = null
  modalError.value = ''
}

function generateCode() {
  const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
  let code = ''
  for (let i = 0; i < 8; i++) code += chars[Math.floor(Math.random() * chars.length)]
  modalForm.code = code
}

function openCreateModal() {
  resetForm()
  showModal.value = true
}

function openEditModal(code: DiscountCode) {
  editingId.value = code.id
  modalForm.code = code.code
  modalForm.discount_type = code.discount_type
  modalForm.discount_value = trimDecimal(code.discount_value)
  modalForm.min_order_amount = trimDecimal(code.min_order_amount)
  modalForm.max_uses = code.max_uses?.toString() ?? ''
  modalForm.valid_from = code.valid_from.slice(0, 16)
  modalForm.valid_until = code.valid_until?.slice(0, 16) ?? ''
  modalForm.is_active = code.is_active
  modalError.value = ''
  showModal.value = true
}

async function loadCodes() {
  loading.value = true
  try {
    const res = await listDiscountCodes()
    codes.value = res.results
    selectedIds.value = new Set()
  } catch {
    errorMessage.value = 'Error al cargar los códigos'
  } finally {
    loading.value = false
  }
}

async function handleSave() {
  if (saving.value) return
  if (!modalForm.code.trim() || !modalForm.discount_value) {
    modalError.value = 'Código y valor son obligatorios.'
    return
  }
  if (!modalForm.valid_from) {
    modalError.value = 'La fecha "Válido desde" es obligatoria.'
    return
  }
  saving.value = true
  modalError.value = ''
  try {
    const payload = {
      code: modalForm.code,
      discount_type: modalForm.discount_type,
      discount_value: modalForm.discount_value,
      min_order_amount: modalForm.min_order_amount || '0',
      max_uses: modalForm.max_uses ? Number(modalForm.max_uses) : null,
      valid_from: new Date(modalForm.valid_from).toISOString(),
      valid_until: modalForm.valid_until ? new Date(modalForm.valid_until).toISOString() : null,
      is_active: modalForm.is_active,
    }
    if (editingId.value) {
      await updateDiscountCode(editingId.value, payload)
    } else {
      await createDiscountCode(payload)
    }
    showModal.value = false
    await loadCodes()
  } catch (err: any) {
    modalError.value = extractErrorMessage(err, 'Error al guardar')
  } finally {
    saving.value = false
  }
}

async function handleDeactivate() {
  if (!deactivatingCode.value) return
  deactivating.value = true
  errorMessage.value = ''
  try {
    await setDiscountCodeActive(deactivatingCode.value.id, false)
    deactivatingCode.value = null
    await loadCodes()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al desactivar')
  } finally {
    deactivating.value = false
  }
}

async function handleActivate(code: DiscountCode) {
  activating.value = true
  errorMessage.value = ''
  try {
    await setDiscountCodeActive(code.id, true)
    await loadCodes()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al activar')
  } finally {
    activating.value = false
  }
}

async function handleDelete() {
  if (!deletingCode.value) return
  deleting.value = true
  deleteError.value = ''
  try {
    await deleteDiscountCode(deletingCode.value.id)
    deletingCode.value = null
    await loadCodes()
  } catch (err: any) {
    deleteError.value = extractErrorMessage(err, 'Error al eliminar')
  } finally {
    deleting.value = false
  }
}

onMounted(loadCodes)
</script>

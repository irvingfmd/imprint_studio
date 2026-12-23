<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-xl font-semibold text-fg">Usuarios</h1>
        <p class="text-line text-sm mt-0.5">Gestión de clientes y administradores</p>
      </div>
      <button
        class="px-4 py-2 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors"
        @click="openCreateModal"
      >
        + Agregar usuario
      </button>
    </div>

    <!-- Filtro por estado (en el servidor: los eliminados no llegan en la lista normal) -->
    <div class="flex gap-2 flex-wrap mb-2" role="group" aria-label="Filtrar por estado">
      <button
        v-for="opt in statusFilters"
        :key="opt.value"
        :class="[
          'px-3 py-1.5 rounded-lg text-xs font-medium transition-colors',
          statusFilter === opt.value
            ? 'bg-brand text-accent-ink'
            : 'bg-surface text-line hover:text-fg border border-line/20',
        ]"
        @click="setStatusFilter(opt.value)"
      >
        {{ opt.label }}
      </button>
    </div>

    <!-- Filtro por rol -->
    <div class="flex items-center justify-between gap-2 mb-4 flex-wrap">
      <div class="flex gap-2 flex-wrap">
        <button
          v-for="opt in roleFilters"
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
      <label v-if="filtered.length > 0" class="flex items-center gap-2 text-xs text-line cursor-pointer select-none">
        <input type="checkbox" :checked="allSelected" @change="toggleSelectAll" class="rounded border-line/30 bg-surface text-brand" />
        Seleccionar todos en esta página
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

    <div v-else-if="filtered.length === 0" class="text-center py-16">
      <IconUsers class="w-10 h-10 mx-auto mb-3 text-line/40" />
      <p class="text-line">No hay usuarios con este filtro</p>
    </div>

    <div v-else class="space-y-2">
      <AppCard v-for="user in filtered" :key="user.id">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div class="flex items-center gap-3 min-w-0">
            <label v-if="!user.is_deleted" class="shrink-0 cursor-pointer" @click.stop>
              <input
                type="checkbox"
                :checked="selectedIds.has(user.id)"
                @change="toggleSelect(user.id)"
                class="rounded border-line/30 bg-surface text-brand"
                :aria-label="`Seleccionar ${fullName(user) || user.phone}`"
              />
            </label>
            <div class="w-9 h-9 rounded-full bg-brand/20 flex items-center justify-center text-fg text-sm font-semibold shrink-0">
              {{ initials(user) }}
            </div>
            <div class="min-w-0">
              <p class="text-fg font-medium text-sm truncate">
                {{ fullName(user) || user.phone }}
              </p>
              <p class="text-line/70 text-xs">{{ user.phone }}</p>
              <p v-if="user.email" class="text-line/70 text-xs">{{ user.email }}</p>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-2 sm:gap-3 sm:shrink-0">
            <span :class="[
              'px-2 py-0.5 rounded-full text-xs font-medium',
              user.role === 'ADMIN'
                ? 'bg-purple-100 text-purple-700 border border-purple-300'
                : 'bg-line/10 text-line border border-line/30',
            ]">
              {{ user.role === 'ADMIN' ? 'Admin' : 'Cliente' }}
            </span>

            <span
              v-if="!user.is_active"
              class="px-2 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-700 border border-red-300"
            >
              {{ user.is_deleted ? 'Eliminado' : 'Inactivo' }}
            </span>

            <AppButton
              v-if="!user.is_active"
              size="sm"
              variant="secondary"
              :loading="reactivating === user.id"
              @click="handleReactivate(user)"
            >
              Reactivar
            </AppButton>

            <AppButton
              v-if="user.role === 'CUSTOMER'"
              size="sm"
              variant="ghost"
              :aria-expanded="openHistory === user.id"
              :aria-controls="`history-${user.id}`"
              @click="toggleHistory(user.id)"
            >
              {{ openHistory === user.id ? 'Ocultar historial' : 'Historial' }}
            </AppButton>

            <div v-if="!user.is_deleted" class="flex gap-1.5">
              <AppButton
                v-if="user.role === 'CUSTOMER'"
                size="sm"
                variant="secondary"
                :loading="changing === user.id"
                @click="handleRoleChange(user, 'ADMIN')"
              >
                Promover
              </AppButton>
              <AppButton
                v-else
                size="sm"
                variant="ghost"
                :loading="changing === user.id"
                @click="handleRoleChange(user, 'CUSTOMER')"
              >
                Degradar
              </AppButton>
              <AppButton
                size="sm"
                variant="danger"
                @click="deletingUser = user"
              >
                Eliminar
              </AppButton>
            </div>
          </div>
        </div>
        <div v-if="openHistory === user.id" :id="`history-${user.id}`" class="mt-3 pt-3 border-t border-line/10 text-sm">
          <p v-if="historyLoading" class="text-line/70">Cargando…</p>
          <p v-else-if="historyError" class="text-danger">{{ historyError }}</p>
          <p v-else-if="history && history.total_orders === 0" class="text-line/70">Todavía no tiene pagos confirmados.</p>
          <dl v-else-if="history" class="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div><dt class="text-xs text-line/70">Pedidos pagados</dt><dd class="text-fg font-medium">{{ history.total_orders }}</dd></div>
            <div><dt class="text-xs text-line/70">Total pagado</dt><dd class="text-fg font-medium">{{ formatMXN(history.total_paid) }}</dd></div>
            <div><dt class="text-xs text-line/70">Ticket promedio</dt><dd class="text-fg font-medium">{{ formatMXN(history.average_ticket) }}</dd></div>
            <div><dt class="text-xs text-line/70">Último pago</dt><dd class="text-fg font-medium">{{ history.last_payment_at ? new Date(history.last_payment_at).toLocaleDateString('es-MX', { day: 'numeric', month: 'short', year: 'numeric' }) : '—' }}</dd></div>
          </dl>
        </div>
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

    <!-- Modal: agregar usuario -->
    <div
      v-if="showCreateModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="showCreateModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-md max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-4">Agregar usuario</h2>
        <div class="space-y-3">
          <AppInput v-model="createForm.first_name" label="Nombre" placeholder="María" tooltip="Nombre del cliente o de quien usa el sistema." />
          <AppInput v-model="createForm.last_name" label="Apellido (opcional)" tooltip="Ayuda a distinguir personas con el mismo nombre." placeholder="López" />
          <AppInput v-model="createForm.phone" label="Teléfono" placeholder="Ej: 9611234567 (el +52 se agrega solo)" tooltip="Su WhatsApp a 10 dígitos. No se puede repetir entre usuarios." />
          <AppInput v-model="createForm.email" label="Correo (opcional)" tooltip="Por si quieres guardarlo; no es obligatorio." placeholder="maria@correo.com" />
          <div>
            <label for="adminusers-rol" class="flex items-center gap-1 text-xs text-line mb-1">Rol <InfoTooltip text="Cliente: alguien que te compra. Administrador: alguien que usa este sistema contigo." /></label>
            <select id="adminusers-rol" aria-label="Rol" v-model="createForm.role" class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg focus:outline-none focus:ring-1 focus:ring-brand">
              <option value="CUSTOMER">Cliente</option>
              <option value="ADMIN">Admin</option>
            </select>
          </div>
        </div>
        <AppAlert :message="createError" class="mt-3" />
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showCreateModal = false">Cancelar</AppButton>
          <AppButton class="flex-1" :loading="creating" @click="handleCreate">Crear</AppButton>
        </div>
      </div>
    </div>

    <!-- Modal: confirmar eliminar usuario -->
    <div
      v-if="deletingUser"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="deletingUser = null"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-2">Eliminar usuario</h2>
        <p class="text-sm text-line mb-4">
          ¿Eliminar a <strong class="text-fg">{{ fullName(deletingUser) || deletingUser.phone }}</strong>? Ya no
          podrá iniciar sesión, pero sus pedidos y pagos se conservan para el historial del negocio.
        </p>
        <p v-if="deleteError" class="text-danger text-xs mb-3">{{ deleteError }}</p>
        <div class="flex gap-2">
          <AppButton variant="ghost" class="flex-1" @click="deletingUser = null">Cancelar</AppButton>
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
          Eliminar {{ selectedIds.size }} usuario{{ selectedIds.size === 1 ? '' : 's' }}
        </h2>
        <p class="text-xs text-line/70 mb-3">
          Ya no podrán iniciar sesión, pero sus pedidos y pagos se conservan para el historial del
          negocio. Tu propia cuenta no se puede eliminar aunque esté seleccionada.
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
import { ref, computed, onMounted } from 'vue'
import AppCard from '@/components/ui/AppCard.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import { IconUsers } from '@/components/ui/icons'
import { listAdminUsers, updateUserRole, createAdminUser, deleteAdminUser, bulkDeleteUsersAdmin, reactivateUser, getCustomerHistory, type CustomerHistory } from '../services/adminService'
import { formatMXN } from '@/utils/formatters'

// --- Historial del cliente (uno abierto a la vez) ---
const openHistory = ref<string | null>(null)
const history = ref<CustomerHistory | null>(null)
const historyLoading = ref(false)
const historyError = ref('')

async function toggleHistory(userId: string): Promise<void> {
  if (openHistory.value === userId) {
    openHistory.value = null
    return
  }
  openHistory.value = userId
  history.value = null
  historyError.value = ''
  historyLoading.value = true
  try {
    const result = await getCustomerHistory(userId)
    if (openHistory.value === userId) history.value = result
  } catch (err) {
    if (openHistory.value === userId) historyError.value = extractErrorMessage(err, 'No se pudo cargar el historial')
  } finally {
    if (openHistory.value === userId) historyLoading.value = false
  }
}
import { useAuthStore } from '@/stores/authStore'
import { useToast } from '@/composables/useToast'
import { extractErrorMessage } from '@/utils/errors'
import type { AdminUser } from '@/types'

const auth = useAuthStore()
const toast = useToast()

const users = ref<AdminUser[]>([])
const loading = ref(true)
const errorMessage = ref('')
const changing = ref<string | null>(null)
const activeFilter = ref<'ALL' | 'CUSTOMER' | 'ADMIN'>('ALL')
const statusFilter = ref<'ALL' | 'active' | 'inactive'>('ALL')
const currentPage = ref(1)
const totalPages = ref(1)
const PAGE_SIZE = 20

const showCreateModal = ref(false)
const creating = ref(false)
const createError = ref('')
const createForm = ref({
  first_name: '',
  last_name: '',
  phone: '',
  email: '',
  role: 'CUSTOMER' as 'CUSTOMER' | 'ADMIN',
})

const deletingUser = ref<AdminUser | null>(null)
const deleting = ref(false)
const deleteError = ref('')

const selectedIds = ref<Set<string>>(new Set())
const showBulkDeleteModal = ref(false)
const bulkDeleting = ref(false)

const statusFilters = [
  { value: 'ALL', label: 'Todos los estados' },
  { value: 'active', label: 'Activos' },
  { value: 'inactive', label: 'Inactivos' },
] as const

const roleFilters = [
  { value: 'ALL', label: 'Todos' },
  { value: 'CUSTOMER', label: 'Clientes' },
  { value: 'ADMIN', label: 'Admins' },
] as const

const filtered = computed(() => {
  if (activeFilter.value === 'ALL') return users.value
  return users.value.filter(u => u.role === activeFilter.value)
})

const allSelected = computed(() => filtered.value.length > 0 && filtered.value.every((u) => selectedIds.value.has(u.id)))

function toggleSelect(userId: string) {
  if (selectedIds.value.has(userId)) selectedIds.value.delete(userId)
  else selectedIds.value.add(userId)
  // Un Set mutado in-place no dispara reactividad — se reasigna para que Vue lo detecte.
  selectedIds.value = new Set(selectedIds.value)
}

function toggleSelectAll() {
  if (allSelected.value) {
    selectedIds.value = new Set()
  } else {
    selectedIds.value = new Set(filtered.value.map((u) => u.id))
  }
}

function fullName(user: AdminUser): string {
  return `${user.first_name} ${user.last_name}`.trim()
}

function initials(user: AdminUser): string {
  return `${user.first_name[0] ?? ''}${user.last_name[0] ?? ''}`.toUpperCase() || '?'
}

async function load(page: number) {
  loading.value = true
  errorMessage.value = ''
  try {
    const result = await listAdminUsers({
      page,
      page_size: PAGE_SIZE,
      status: statusFilter.value === 'ALL' ? undefined : statusFilter.value,
    })
    users.value = result.results
    totalPages.value = result.num_pages ?? 1
    currentPage.value = page
    selectedIds.value = new Set()
  } catch {
    errorMessage.value = 'Error al cargar los usuarios.'
  } finally {
    loading.value = false
  }
}

function setFilter(value: typeof activeFilter.value) {
  activeFilter.value = value
}

const reactivating = ref<string | null>(null)

async function handleReactivate(user: AdminUser) {
  if (reactivating.value) return
  reactivating.value = user.id
  errorMessage.value = ''
  try {
    await reactivateUser(user.id)
    await load(currentPage.value)
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al reactivar el usuario')
  } finally {
    reactivating.value = null
  }
}

async function setStatusFilter(value: typeof statusFilter.value) {
  if (statusFilter.value === value) return
  statusFilter.value = value
  await load(1)
}

async function goToPage(page: number) {
  await load(page)
}

async function handleRoleChange(user: AdminUser, newRole: 'CUSTOMER' | 'ADMIN') {
  if (user.id === auth.user?.id) {
    errorMessage.value = 'No puedes cambiar tu propio rol.'
    return
  }
  changing.value = user.id
  try {
    const updated = await updateUserRole(user.id, newRole)
    const idx = users.value.findIndex(u => u.id === updated.id)
    if (idx !== -1) users.value[idx] = updated
    errorMessage.value = ''
    toast.show(`Rol de ${fullName(user) || user.phone} actualizado a ${newRole === 'ADMIN' ? 'Admin' : 'Cliente'}.`)
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al cambiar el rol.')
  } finally {
    changing.value = null
  }
}

function openCreateModal() {
  createForm.value = { first_name: '', last_name: '', phone: '', email: '', role: 'CUSTOMER' }
  createError.value = ''
  showCreateModal.value = true
}

async function handleCreate() {
  if (creating.value) return
  createError.value = ''
  if (!createForm.value.first_name.trim()) { createError.value = 'El nombre es obligatorio.'; return }
  if (!createForm.value.phone.trim()) { createError.value = 'El teléfono es obligatorio.'; return }

  creating.value = true
  try {
    await createAdminUser({
      phone: createForm.value.phone.trim(),
      first_name: createForm.value.first_name.trim(),
      last_name: createForm.value.last_name.trim() || undefined,
      email: createForm.value.email.trim() || undefined,
      role: createForm.value.role,
    })
    showCreateModal.value = false
    toast.show('Usuario creado.')
    await load(currentPage.value)
  } catch (err: any) {
    createError.value = extractErrorMessage(err, 'Error al crear el usuario.')
  } finally {
    creating.value = false
  }
}

async function handleDelete() {
  if (!deletingUser.value) return
  deleteError.value = ''
  deleting.value = true
  try {
    await deleteAdminUser(deletingUser.value.id)
    deletingUser.value = null
    toast.show('Usuario eliminado.')
    await load(currentPage.value)
  } catch (err: any) {
    deleteError.value = extractErrorMessage(err, 'Error al eliminar el usuario.')
  } finally {
    deleting.value = false
  }
}

async function handleBulkDelete() {
  bulkDeleting.value = true
  errorMessage.value = ''
  try {
    const result = await bulkDeleteUsersAdmin(Array.from(selectedIds.value))
    showBulkDeleteModal.value = false
    selectedIds.value = new Set()
    if (result.failed.length === 0) {
      toast.show(`${result.deleted.length} usuario${result.deleted.length === 1 ? '' : 's'} eliminado${result.deleted.length === 1 ? '' : 's'}.`, 'info')
    } else {
      const reasons = result.failed.map((f) => f.reason).join(' ')
      toast.show(
        `${result.deleted.length} eliminado${result.deleted.length === 1 ? '' : 's'}, ${result.failed.length} no se pudo${result.failed.length === 1 ? '' : 'ieron'} eliminar: ${reasons}`,
        'error',
      )
    }
    await load(currentPage.value)
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al eliminar los usuarios seleccionados')
    showBulkDeleteModal.value = false
  } finally {
    bulkDeleting.value = false
  }
}

onMounted(() => load(1))
</script>

<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-xl font-semibold text-fg">Materiales</h1>
        <p class="text-line text-sm mt-0.5">Catálogo de filamentos y resinas</p>
        <p class="text-line/70 text-xs mt-1">Toca un material o un color para marcarlo disponible o agotado — sin abrir formularios.</p>
      </div>
      <div class="flex gap-2">
        <button
          :class="[
            'px-3 py-1.5 rounded-lg text-xs font-medium transition-colors',
            inStockOnly ? 'bg-brand text-accent-ink' : 'bg-surface text-line border border-line/20 hover:text-fg',
          ]"
          @click="inStockOnly = !inStockOnly"
        >
          Solo disponibles
        </button>
        <button
          class="px-4 py-2 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors"
          @click="openCreateModal"
        >
          + Nuevo material
        </button>
      </div>
    </div>

    <label v-if="materials.length > 0" class="flex items-center gap-2 text-xs text-line cursor-pointer select-none mb-2">
      <input type="checkbox" :checked="allSelected" @change="toggleSelectAll" class="rounded border-line/30 bg-surface text-brand" />
      Seleccionar todos en esta página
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
      <div v-for="i in 4" :key="i" class="h-20 bg-surface rounded-xl animate-pulse" />
    </div>

    <div v-else-if="materials.length === 0" class="text-center py-16">
      <IconBeaker class="w-10 h-10 mx-auto mb-3 text-line/40" />
      <p class="text-line">No hay materiales registrados</p>
    </div>

    <div v-else class="space-y-2">
      <div
        v-for="m in materials"
        :key="m.id"
        class="bg-surface border border-line/20 rounded-xl px-4 py-3"
      >
        <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
          <label class="shrink-0 cursor-pointer">
            <input
              type="checkbox"
              :checked="selectedIds.has(m.id)"
              @change="toggleSelect(m.id)"
              class="rounded border-line/30 bg-surface text-brand"
              :aria-label="`Seleccionar ${m.name}`"
            />
          </label>
          <div class="flex-1 min-w-[12rem]">
            <div class="flex flex-wrap items-center gap-2">
              <p class="text-fg text-sm font-medium">{{ m.brand ? `${m.brand} ${m.name}` : m.name }}</p>
              <span class="text-xs px-1.5 py-0.5 rounded bg-line/10 text-line">{{ materialTypeLabel(m.material_type) }}</span>
              <button
                type="button"
                :disabled="togglingMaterial === m.id"
                :class="[
                  'text-xs px-2 py-0.5 rounded-full border transition-colors disabled:opacity-50 cursor-pointer',
                  m.in_stock
                    ? 'bg-green-900/40 text-green-300 border-green-800 hover:bg-green-900/60'
                    : 'bg-red-900/40 text-red-300 border-red-800 hover:bg-red-900/60',
                ]"
                :title="m.in_stock ? 'Disponible — clic para marcar agotado' : 'Agotado — clic para marcar disponible'"
                @click="handleToggleMaterial(m)"
              >{{ m.in_stock ? 'Disponible' : 'Agotado' }}</button>
              <span v-if="!m.is_active" class="text-xs px-1.5 py-0.5 rounded bg-line/20 text-line">Inactivo</span>
            </div>
            <div class="flex items-center gap-1.5 mt-1.5 flex-wrap">
              <button
                v-for="color in m.available_colors"
                :key="color.name"
                type="button"
                :disabled="togglingColor === `${m.id}:${color.name}`"
                :class="[
                  'text-xs px-2 py-0.5 rounded-full border transition-colors disabled:opacity-50 cursor-pointer',
                  color.in_stock
                    ? 'bg-green-900/40 text-green-300 border-green-800 hover:bg-green-900/60'
                    : 'bg-line/10 text-line/70 border-line/15 line-through hover:text-line/70',
                ]"
                :title="color.in_stock ? 'Disponible — clic para marcar agotado' : 'Agotado — clic para marcar disponible'"
                @click="handleToggleColor(m, color)"
              >{{ color.name }}</button>
              <span v-if="m.available_colors.length === 0" class="text-xs text-line/70">Sin colores registrados</span>
            </div>
          </div>

          <div class="text-right shrink-0">
            <button
              type="button"
              class="text-sm text-line hover:text-fg underline decoration-dotted underline-offset-2"
              title="Ver historial de precio"
              @click="openHistoryModal(m)"
            >${{ m.price_per_kg }}/kg</button>
          </div>

          <div class="flex gap-1 shrink-0">
            <button class="px-2 py-1 text-xs rounded bg-line/10 text-line hover:bg-line/20" @click="openEditModal(m)">Editar</button>
            <button class="px-2 py-1 text-xs rounded bg-red-100 text-red-700 hover:bg-red-100" @click="deletingMaterial = m">Eliminar</button>
          </div>
        </div>
      </div>
    </div>

    <AppAlert :message="errorMessage" class="mt-4" />

    <!-- Modal: crear/editar material -->
    <div
      v-if="showFormModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="showFormModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-md max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-4">{{ editingMaterial ? 'Editar material' : 'Nuevo material' }}</h2>
        <div class="space-y-3">
          <AppInput v-model="form.name" label="Nombre" placeholder="Ej: PLA+" tooltip="Cómo identificas el material (ej. PLA+, PETG seda)." />
          <div>
            <label for="adminmaterials-tipo" class="flex items-center gap-1 text-xs text-line mb-1">Tipo <InfoTooltip text="La familia del material: PLA, PETG, ABS, TPU, resina u otro." /></label>
            <select id="adminmaterials-tipo" aria-label="Tipo" v-model="form.material_type" class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg focus:outline-none focus:ring-1 focus:ring-brand">
              <option v-for="t in materialTypes" :key="t.value" :value="t.value">{{ t.label }}</option>
            </select>
          </div>
          <AppInput v-model="form.brand" label="Marca (opcional)" tooltip="Quién lo fabrica (ej. eSUN, SUNLU)." placeholder="Ej: eSUN" />
          <AppInput v-model="form.price_per_kg" label="Precio por kg (MXN)" tooltip="Lo que te cuesta un kilo. Se usa para calcular el costo del material al cotizar o en el catálogo." type="number" placeholder="350" />
          <div>
            <label class="flex items-center gap-1 text-xs text-line mb-1">Colores <InfoTooltip text="Los colores que manejas de este material. En la lista, toca un color para marcarlo como disponible o agotado." /></label>
            <div v-if="formColors.length > 0" class="flex flex-wrap gap-1.5 mb-2">
              <span
                v-for="color in formColors"
                :key="color.name"
                class="inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full bg-line/10 text-line border border-line/20"
              >
                {{ color.name }}
                <button type="button" class="text-line/70 hover:text-danger" aria-label="Quitar color" @click="removeFormColor(color.name)">✕</button>
              </span>
            </div>
            <div class="flex gap-2">
              <input
                v-model="newColorName"
                placeholder="Ej: Negro, Blanco, Rojo"
                class="flex-1 bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg placeholder-line/50 focus:outline-none focus:ring-1 focus:ring-brand"
                @keydown.enter.prevent="addFormColor"
              />
              <button
                type="button"
                class="px-3 py-2 bg-line/10 rounded-lg text-xs text-line hover:bg-line/20 transition-colors"
                @click="addFormColor"
              >Agregar</button>
            </div>
            <p class="text-line/70 text-[11px] mt-1">Puedes agregar varios de un jalón separándolos con comas. Se agregan como disponibles — puedes cambiarlo después desde la lista.</p>
          </div>
          <label class="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" v-model="form.in_stock" class="rounded border-line/30 bg-surface text-brand" />
            <span class="text-sm text-line">Disponible</span>
          </label>
          <label class="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" v-model="form.is_active" class="rounded border-line/30 bg-surface text-brand" />
            <span class="text-sm text-line">Activo</span>
          </label>
        </div>
        <AppAlert :message="formError" class="mt-3" />
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showFormModal = false">Cancelar</AppButton>
          <AppButton class="flex-1" :loading="saving" @click="handleSave">{{ editingMaterial ? 'Guardar' : 'Crear' }}</AppButton>
        </div>
      </div>
    </div>

    <!-- Modal: historial de precio -->
    <div
      v-if="showHistoryModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="showHistoryModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-1">Historial de precio</h2>
        <p class="text-xs text-line/70 mb-4">{{ historyMaterialName }}</p>

        <div v-if="loadingHistory" class="text-sm text-line/70 py-4 text-center">Cargando...</div>
        <div v-else-if="priceHistory.length === 0" class="text-sm text-line/70 py-4 text-center">Sin historial registrado.</div>
        <ul v-else class="space-y-2 max-h-72 overflow-y-auto">
          <li
            v-for="(entry, i) in priceHistory"
            :key="entry.id"
            class="flex items-center justify-between text-sm border-b border-line/10 pb-2 last:border-0"
          >
            <div>
              <p :class="i === 0 ? 'text-fg font-medium' : 'text-line'">${{ entry.price_per_kg }}/kg</p>
              <p class="text-xs text-line/70">
                {{ new Date(entry.created_at).toLocaleDateString('es-MX', { day: 'numeric', month: 'short', year: 'numeric' }) }}
                <span v-if="entry.changed_by_name"> — {{ entry.changed_by_name }}</span>
              </p>
            </div>
            <span v-if="i === 0" class="text-xs px-1.5 py-0.5 rounded bg-brand/20 text-brand">Actual</span>
          </li>
        </ul>

        <AppButton variant="ghost" class="w-full mt-4" @click="showHistoryModal = false">Cerrar</AppButton>
      </div>
    </div>

    <!-- Modal: confirmar eliminar material -->
    <div
      v-if="deletingMaterial"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="deletingMaterial = null"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-2">Eliminar material</h2>
        <p class="text-sm text-line mb-4">
          ¿Eliminar <strong class="text-fg">{{ deletingMaterial.brand ? `${deletingMaterial.brand} ${deletingMaterial.name}` : deletingMaterial.name }}</strong>
          del catálogo? Esta acción no se puede deshacer, incluido su historial de precio. Si solo se agotó
          temporalmente, márcalo "Agotado" en vez de eliminarlo.
        </p>
        <p v-if="deleteError" class="text-danger text-xs mb-3">{{ deleteError }}</p>
        <div class="flex gap-2">
          <AppButton variant="ghost" class="flex-1" @click="deletingMaterial = null">Cancelar</AppButton>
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
          Eliminar {{ selectedIds.size }} material{{ selectedIds.size === 1 ? '' : 'es' }}
        </h2>
        <p class="text-xs text-line/70 mb-3">
          Se eliminan del catálogo en definitiva, incluido su historial de precio. Si solo se agotaron
          temporalmente, márcalos "Agotado" en vez de eliminarlos.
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
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import { IconBeaker } from '@/components/ui/icons'
import {
  listMaterials, createMaterial, updateMaterial, deleteMaterial, bulkDeleteMaterialsAdmin,
  setMaterialStock, setMaterialColorStock, getMaterialPriceHistory,
} from '../services/adminService'
import type { MaterialPriceHistoryEntry } from '../services/adminService'
import { trimDecimal } from '@/utils/formatters'
import { extractErrorMessage } from '@/utils/errors'
import { useToast } from '@/composables/useToast'
import type { Material, MaterialColor } from '@/types'

const toast = useToast()

const materials = ref<Material[]>([])
const loading = ref(true)
const errorMessage = ref('')
const inStockOnly = ref(false)
const togglingColor = ref<string | null>(null)
const togglingMaterial = ref<string | null>(null)

const showHistoryModal = ref(false)
const historyMaterialName = ref('')
const priceHistory = ref<MaterialPriceHistoryEntry[]>([])
const loadingHistory = ref(false)

const deletingMaterial = ref<Material | null>(null)
const deleting = ref(false)
const deleteError = ref('')

async function handleDelete() {
  if (!deletingMaterial.value) return
  deleting.value = true
  deleteError.value = ''
  try {
    await deleteMaterial(deletingMaterial.value.id)
    deletingMaterial.value = null
    await loadMaterials()
  } catch (err: any) {
    deleteError.value = extractErrorMessage(err, 'Error al eliminar')
  } finally {
    deleting.value = false
  }
}

const selectedIds = ref<Set<string>>(new Set())
const showBulkDeleteModal = ref(false)
const bulkDeleting = ref(false)
const allSelected = computed(() => materials.value.length > 0 && materials.value.every((m) => selectedIds.value.has(m.id)))

function toggleSelect(materialId: string) {
  if (selectedIds.value.has(materialId)) selectedIds.value.delete(materialId)
  else selectedIds.value.add(materialId)
  // Un Set mutado in-place no dispara reactividad — se reasigna para que Vue lo detecte.
  selectedIds.value = new Set(selectedIds.value)
}

function toggleSelectAll() {
  if (allSelected.value) {
    selectedIds.value = new Set()
  } else {
    selectedIds.value = new Set(materials.value.map((m) => m.id))
  }
}

async function handleBulkDelete() {
  bulkDeleting.value = true
  errorMessage.value = ''
  try {
    const result = await bulkDeleteMaterialsAdmin(Array.from(selectedIds.value))
    showBulkDeleteModal.value = false
    selectedIds.value = new Set()
    if (result.failed.length === 0) {
      toast.show(`${result.deleted.length} material${result.deleted.length === 1 ? '' : 'es'} eliminado${result.deleted.length === 1 ? '' : 's'}.`, 'info')
    } else {
      const reasons = result.failed.map((f) => f.reason).join(' ')
      toast.show(
        `${result.deleted.length} eliminado${result.deleted.length === 1 ? '' : 's'}, ${result.failed.length} no se pudo${result.failed.length === 1 ? '' : 'ieron'} eliminar: ${reasons}`,
        'error',
      )
    }
    await loadMaterials()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al eliminar los materiales seleccionados')
    showBulkDeleteModal.value = false
  } finally {
    bulkDeleting.value = false
  }
}

async function openHistoryModal(m: Material) {
  historyMaterialName.value = m.brand ? `${m.brand} ${m.name}` : m.name
  showHistoryModal.value = true
  loadingHistory.value = true
  priceHistory.value = []
  try {
    priceHistory.value = await getMaterialPriceHistory(m.id)
  } catch {
    errorMessage.value = 'Error al cargar el historial de precio'
  } finally {
    loadingHistory.value = false
  }
}

const showFormModal = ref(false)
const editingMaterial = ref<Material | null>(null)
const saving = ref(false)
const formError = ref('')
const formColors = ref<MaterialColor[]>([])
const newColorName = ref('')
const form = ref({
  name: '',
  material_type: 'PLA',
  brand: '',
  price_per_kg: '',
  in_stock: true,
  is_active: true,
})

const materialTypes = [
  { value: 'PLA', label: 'PLA' },
  { value: 'PETG', label: 'PETG' },
  { value: 'ABS', label: 'ABS' },
  { value: 'TPU', label: 'TPU' },
  { value: 'RESIN', label: 'Resina' },
  { value: 'OTHER', label: 'Otro' },
]

function materialTypeLabel(value: string): string {
  return materialTypes.find(t => t.value === value)?.label ?? value
}

function openCreateModal() {
  editingMaterial.value = null
  form.value = { name: '', material_type: 'PLA', brand: '', price_per_kg: '', in_stock: true, is_active: true }
  formColors.value = []
  newColorName.value = ''
  formError.value = ''
  showFormModal.value = true
}

function openEditModal(m: Material) {
  editingMaterial.value = m
  form.value = {
    name: m.name,
    material_type: m.material_type,
    brand: m.brand,
    price_per_kg: trimDecimal(m.price_per_kg),
    in_stock: m.in_stock,
    is_active: m.is_active,
  }
  formColors.value = m.available_colors.map(c => ({ ...c }))
  newColorName.value = ''
  formError.value = ''
  showFormModal.value = true
}

function addFormColor() {
  // Acepta uno ("Negro") o varios separados por coma ("Negro, Blanco, Rojo") en una sola pasada.
  const names = newColorName.value.split(',').map(n => n.trim()).filter(Boolean)
  if (names.length === 0) return

  const skipped: string[] = []
  for (const name of names) {
    const exists = formColors.value.some(c => c.name.toLowerCase() === name.toLowerCase())
    if (exists) { skipped.push(name); continue }
    formColors.value.push({ name, in_stock: true })
  }
  newColorName.value = ''
  formError.value = skipped.length > 0 ? `Ya estaban en la lista: ${skipped.join(', ')}` : ''
}

function removeFormColor(name: string) {
  formColors.value = formColors.value.filter(c => c.name !== name)
}

async function loadMaterials() {
  loading.value = true
  errorMessage.value = ''
  try {
    const res = await listMaterials({ in_stock_only: inStockOnly.value })
    materials.value = res.results
    selectedIds.value = new Set()
  } catch {
    errorMessage.value = 'Error al cargar materiales'
  } finally {
    loading.value = false
  }
}

async function handleSave() {
  if (saving.value) return
  formError.value = ''
  if (!form.value.name.trim()) { formError.value = 'El nombre es obligatorio'; return }
  if (!form.value.price_per_kg || Number(form.value.price_per_kg) <= 0) { formError.value = 'El precio debe ser mayor a 0'; return }

  const payload = { ...form.value, available_colors: formColors.value }

  saving.value = true
  try {
    if (editingMaterial.value) {
      await updateMaterial(editingMaterial.value.id, payload)
    } else {
      await createMaterial(payload)
    }
    showFormModal.value = false
    await loadMaterials()
  } catch (err: any) {
    formError.value = extractErrorMessage(err, 'Error al guardar')
  } finally {
    saving.value = false
  }
}

async function handleToggleMaterial(material: Material) {
  togglingMaterial.value = material.id
  errorMessage.value = ''
  const nextInStock = !material.in_stock
  // Optimista: se ve el cambio de inmediato, se revierte si falla la petición.
  material.in_stock = nextInStock
  try {
    await setMaterialStock(material.id, nextInStock)
  } catch (err: any) {
    material.in_stock = !nextInStock
    errorMessage.value = extractErrorMessage(err, 'Error al actualizar el material')
  } finally {
    togglingMaterial.value = null
  }
}

async function handleToggleColor(material: Material, color: MaterialColor) {
  const key = `${material.id}:${color.name}`
  togglingColor.value = key
  errorMessage.value = ''
  const nextInStock = !color.in_stock
  // Optimista: se ve el cambio de inmediato, se revierte si falla la petición.
  color.in_stock = nextInStock
  try {
    await setMaterialColorStock(material.id, color.name, nextInStock)
  } catch (err: any) {
    color.in_stock = !nextInStock
    errorMessage.value = extractErrorMessage(err, 'Error al actualizar el color')
  } finally {
    togglingColor.value = null
  }
}

watch(inStockOnly, () => loadMaterials())
onMounted(() => loadMaterials())
</script>

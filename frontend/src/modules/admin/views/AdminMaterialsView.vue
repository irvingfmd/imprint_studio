<template>
  <div class="p-6 max-w-5xl">
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-xl font-semibold text-white">Materiales</h1>
        <p class="text-line text-sm mt-0.5">Catálogo de filamentos y resinas</p>
        <p class="text-line/60 text-xs mt-1">Toca un material o un color para marcarlo disponible o agotado — sin abrir formularios.</p>
      </div>
      <div class="flex gap-2">
        <button
          :class="[
            'px-3 py-1.5 rounded-lg text-xs font-medium transition-colors',
            inStockOnly ? 'bg-brand text-accent-ink' : 'bg-surface text-line border border-line/20 hover:text-white',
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
        <div class="flex items-center gap-4">
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2">
              <p class="text-white text-sm font-medium">{{ m.brand ? `${m.brand} ${m.name}` : m.name }}</p>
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
                    : 'bg-line/10 text-line/50 border-line/15 line-through hover:text-line/70',
                ]"
                :title="color.in_stock ? 'Disponible — clic para marcar agotado' : 'Agotado — clic para marcar disponible'"
                @click="handleToggleColor(m, color)"
              >{{ color.name }}</button>
              <span v-if="m.available_colors.length === 0" class="text-xs text-line/70">Sin colores registrados</span>
            </div>
          </div>

          <div class="text-right shrink-0">
            <p class="text-sm text-line">${{ m.price_per_kg }}/kg</p>
          </div>

          <div class="flex gap-1 shrink-0">
            <button class="px-2 py-1 text-xs rounded bg-line/10 text-line hover:bg-line/20" @click="openEditModal(m)">Editar</button>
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
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-md">
        <h3 class="text-lg font-semibold text-white mb-4">{{ editingMaterial ? 'Editar material' : 'Nuevo material' }}</h3>
        <div class="space-y-3">
          <AppInput v-model="form.name" label="Nombre" placeholder="Ej: PLA+" />
          <div>
            <label class="block text-xs text-line mb-1">Tipo</label>
            <select v-model="form.material_type" class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:ring-1 focus:ring-brand">
              <option v-for="t in materialTypes" :key="t.value" :value="t.value">{{ t.label }}</option>
            </select>
          </div>
          <AppInput v-model="form.brand" label="Marca (opcional)" placeholder="Ej: eSUN" />
          <AppInput v-model="form.price_per_kg" label="Precio por kg (MXN)" type="number" placeholder="350" />
          <div>
            <label class="block text-xs text-line mb-1">Colores</label>
            <div v-if="formColors.length > 0" class="flex flex-wrap gap-1.5 mb-2">
              <span
                v-for="color in formColors"
                :key="color.name"
                class="inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full bg-line/10 text-line border border-line/20"
              >
                {{ color.name }}
                <button type="button" class="text-line/60 hover:text-red-400" aria-label="Quitar color" @click="removeFormColor(color.name)">✕</button>
              </span>
            </div>
            <div class="flex gap-2">
              <input
                v-model="newColorName"
                placeholder="Ej: Negro, Blanco, Rojo"
                class="flex-1 bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-white placeholder-line/50 focus:outline-none focus:ring-1 focus:ring-brand"
                @keydown.enter.prevent="addFormColor"
              />
              <button
                type="button"
                class="px-3 py-2 bg-line/10 rounded-lg text-xs text-line hover:bg-line/20 transition-colors"
                @click="addFormColor"
              >Agregar</button>
            </div>
            <p class="text-line/60 text-[11px] mt-1">Puedes agregar varios de un jalón separándolos con comas. Se agregan como disponibles — puedes cambiarlo después desde la lista.</p>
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
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import { IconBeaker } from '@/components/ui/icons'
import { listMaterials, createMaterial, updateMaterial, setMaterialStock, setMaterialColorStock } from '../services/adminService'
import { trimDecimal } from '@/utils/formatters'
import { extractErrorMessage } from '@/utils/errors'
import type { Material, MaterialColor } from '@/types'

const materials = ref<Material[]>([])
const loading = ref(true)
const errorMessage = ref('')
const inStockOnly = ref(false)
const togglingColor = ref<string | null>(null)
const togglingMaterial = ref<string | null>(null)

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
  } catch {
    errorMessage.value = 'Error al cargar materiales'
  } finally {
    loading.value = false
  }
}

async function handleSave() {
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

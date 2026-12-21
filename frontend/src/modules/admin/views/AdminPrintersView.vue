<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-xl font-semibold text-fg">Impresoras</h1>
        <p class="text-line text-sm mt-0.5">Catálogo de impresoras 3D disponibles</p>
      </div>
      <AppButton size="sm" @click="openCreate">+ Nueva impresora</AppButton>
    </div>

    <div v-if="loading" class="space-y-3">
      <div v-for="i in 4" :key="i" class="h-16 bg-surface rounded-xl animate-pulse" />
    </div>

    <template v-else>
      <AppCard v-if="printers.length === 0" class="text-center text-line/70 py-8">
        No hay impresoras registradas.
      </AppCard>

      <div v-else class="space-y-2">
        <div
          v-for="p in printers"
          :key="p.id"
          class="flex flex-wrap items-center gap-x-4 gap-y-2 bg-surface rounded-xl px-4 py-3 border border-line/20"
        >
          <div class="flex-1 min-w-[12rem]">
            <p class="text-sm font-medium text-fg">{{ p.brand ? `${p.brand} ${p.name}` : p.name }}</p>
            <p class="text-xs text-line/70 mt-0.5">
              {{ p.power_watts }}W promedio
              <span v-if="p.max_power_watts"> · {{ p.max_power_watts }}W máx. técnico</span>
              <span v-if="p.purchase_cost && p.estimated_lifetime_hours"> · Depreciación activa</span>
            </p>
          </div>
          <span
            :class="p.is_active ? 'text-green-700 bg-green-100 border-green-300' : 'text-line bg-line/10 border-line/20'"
            class="text-xs px-2 py-0.5 rounded-full border shrink-0"
          >
            {{ p.is_active ? 'Activa' : 'Inactiva' }}
          </span>
          <div class="flex gap-1.5 shrink-0">
            <button class="px-2 py-1 rounded text-xs bg-line/10 text-line hover:bg-line/20 transition-colors" @click="openEdit(p)">Editar</button>
            <button class="text-xs text-danger hover:text-danger/80 px-2 py-1" @click="confirmDelete(p)">Eliminar</button>
          </div>
        </div>
      </div>
    </template>

    <AppAlert :message="errorMessage" class="mt-4" />

    <!-- Modal: crear / editar -->
    <div
      v-if="showForm"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="showForm = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-4">{{ editingId ? 'Editar' : 'Nueva' }} impresora</h2>
        <div class="space-y-3">
          <AppInput v-model="form.name" label="Nombre del modelo" tooltip="Cómo se llama la impresora (ej. A1, X1 Carbon). Así aparece al cotizar." placeholder="Ej: X1 Carbon" :error="formErrors.name" />
          <AppInput v-model="form.brand" label="Marca" tooltip="Quién la fabrica (ej. Bambu Lab)." placeholder="Ej: Bambu Lab" />
          <AppInput v-model="form.power_watts" label="Potencia promedio (W)" tooltip="Los watts que gasta en promedio al imprimir. Con esto se calcula la luz de cada trabajo. La A1 con AMS Lite gasta alrededor de 120 W en promedio." type="number" placeholder="350" :error="formErrors.power_watts" />
          <AppInput v-model="form.max_power_watts" label="Potencia máxima técnica (W)" tooltip="Opcional. El consumo máximo de la ficha técnica; solo informativo, no cambia el precio." type="number" placeholder="1000 (opcional)" />
          <AppInput v-model="form.purchase_cost" label="Costo de compra (MXN, opcional)" tooltip="Lo que pagaste por la impresora. Junto con la vida útil, calcula el desgaste que se cobra por hora de impresión." type="number" placeholder="12000" />
          <AppInput v-model="form.estimated_lifetime_hours" label="Vida útil estimada en horas (opcional)" tooltip="Cuántas horas crees que imprimirá antes de reemplazarla. Desgaste por hora = costo de compra ÷ vida útil." type="number" placeholder="5000" />
          <p class="text-xs text-line/70 -mt-1">Si llenas ambos, la cotización cobra la depreciación de esta impresora automáticamente.</p>
          <label class="flex items-center gap-2 text-sm text-line cursor-pointer">
            <input v-model="form.is_active" type="checkbox" class="rounded" />
            Activa
          </label>
        </div>
        <div class="flex gap-2 mt-5">
          <AppButton variant="ghost" class="flex-1" @click="showForm = false">Cancelar</AppButton>
          <AppButton class="flex-1" :loading="saving" @click="handleSave">
            {{ editingId ? 'Guardar' : 'Crear' }}
          </AppButton>
        </div>
      </div>
    </div>

    <!-- Modal: confirmar eliminar -->
    <div
      v-if="deletingPrinter"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="deletingPrinter = null"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-2">Eliminar impresora</h2>
        <p class="text-sm text-line mb-4">
          ¿Eliminar <strong class="text-fg">{{ deletingPrinter.brand ? `${deletingPrinter.brand} ${deletingPrinter.name}` : deletingPrinter.name }}</strong>?
          Esta acción no se puede deshacer.
        </p>
        <div class="flex gap-2">
          <AppButton variant="ghost" class="flex-1" @click="deletingPrinter = null">Cancelar</AppButton>
          <AppButton variant="danger" class="flex-1" :loading="deleting" @click="handleDelete">Eliminar</AppButton>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import AppCard from '@/components/ui/AppCard.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import { listPrinters, createPrinter, updatePrinter, deletePrinter } from '../services/adminService'
import { useToast } from '@/composables/useToast'
import { extractErrorMessage } from '@/utils/errors'
import { trimDecimal } from '@/utils/formatters'
import type { Printer } from '@/types'

const toast = useToast()

const printers = ref<Printer[]>([])
const loading = ref(true)
const errorMessage = ref('')
const showForm = ref(false)
const saving = ref(false)
const deleting = ref(false)
const editingId = ref<string | null>(null)
const deletingPrinter = ref<Printer | null>(null)

const form = ref({
  name: '',
  brand: '',
  power_watts: '',
  max_power_watts: '',
  purchase_cost: '',
  estimated_lifetime_hours: '',
  is_active: true,
})
const formErrors = ref<Record<string, string>>({})

async function load() {
  printers.value = await listPrinters()
}

onMounted(async () => {
  try {
    await load()
  } catch {
    errorMessage.value = 'Error al cargar las impresoras'
  } finally {
    loading.value = false
  }
})

function openCreate() {
  editingId.value = null
  form.value = {
    name: '',
    brand: '',
    power_watts: '',
    max_power_watts: '',
    purchase_cost: '',
    estimated_lifetime_hours: '',
    is_active: true,
  }
  formErrors.value = {}
  showForm.value = true
}

function openEdit(p: Printer) {
  editingId.value = p.id
  form.value = {
    name: p.name,
    brand: p.brand,
    power_watts: String(p.power_watts),
    max_power_watts: p.max_power_watts != null ? String(p.max_power_watts) : '',
    purchase_cost: p.purchase_cost != null ? trimDecimal(p.purchase_cost) : '',
    estimated_lifetime_hours: p.estimated_lifetime_hours != null ? String(p.estimated_lifetime_hours) : '',
    is_active: p.is_active,
  }
  formErrors.value = {}
  showForm.value = true
}

function confirmDelete(p: Printer) {
  deletingPrinter.value = p
}

function validate(): boolean {
  formErrors.value = {}
  if (!form.value.name.trim()) formErrors.value.name = 'Requerido'
  const watts = Number(form.value.power_watts)
  if (!form.value.power_watts || watts <= 0) formErrors.value.power_watts = 'Debe ser mayor a 0'
  return Object.keys(formErrors.value).length === 0
}

async function handleSave() {
  if (saving.value) return
  if (!validate()) return
  saving.value = true
  errorMessage.value = ''
  try {
    const payload = {
      name: form.value.name.trim(),
      brand: form.value.brand.trim(),
      power_watts: Number(form.value.power_watts),
      max_power_watts: form.value.max_power_watts ? Number(form.value.max_power_watts) : null,
      purchase_cost: form.value.purchase_cost ? Number(form.value.purchase_cost) : null,
      estimated_lifetime_hours: form.value.estimated_lifetime_hours ? Number(form.value.estimated_lifetime_hours) : null,
      is_active: form.value.is_active,
    }
    if (editingId.value) {
      await updatePrinter(editingId.value, payload)
      toast.show('Impresora actualizada.')
    } else {
      await createPrinter(payload)
      toast.show('Impresora creada.')
    }
    showForm.value = false
    await load()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al guardar')
  } finally {
    saving.value = false
  }
}

async function handleDelete() {
  if (!deletingPrinter.value) return
  deleting.value = true
  errorMessage.value = ''
  try {
    await deletePrinter(deletingPrinter.value.id)
    toast.show('Impresora eliminada.', 'info')
    deletingPrinter.value = null
    await load()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al eliminar')
    deletingPrinter.value = null
  } finally {
    deleting.value = false
  }
}
</script>

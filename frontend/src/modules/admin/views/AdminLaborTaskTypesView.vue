<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-xl font-semibold text-fg">Categorías de mano de obra</h1>
        <p class="text-line text-sm mt-0.5">Tareas manuales que se capturan al cotizar (post-procesado, empaque, etc.)</p>
      </div>
      <AppButton size="sm" @click="openCreate">+ Nueva categoría</AppButton>
    </div>

    <div v-if="loading" class="space-y-3">
      <div v-for="i in 3" :key="i" class="h-16 bg-surface rounded-xl animate-pulse" />
    </div>

    <template v-else>
      <AppCard v-if="taskTypes.length === 0" class="text-center text-line/70 py-8">
        No hay categorías registradas.
      </AppCard>

      <div v-else class="space-y-2">
        <div
          v-for="t in taskTypes"
          :key="t.id"
          class="flex flex-wrap items-center gap-x-4 gap-y-2 bg-surface rounded-xl px-4 py-3 border border-line/20"
        >
          <div class="flex-1 min-w-[12rem]">
            <p class="text-sm font-medium text-fg">{{ t.name }}</p>
            <p class="text-xs text-line/70 mt-0.5">Orden: {{ t.display_order }}</p>
          </div>
          <span
            :class="t.is_active ? 'text-green-700 bg-green-100 border-green-300' : 'text-line bg-line/10 border-line/20'"
            class="text-xs px-2 py-0.5 rounded-full border shrink-0"
          >
            {{ t.is_active ? 'Activa' : 'Inactiva' }}
          </span>
          <div class="flex gap-1.5 shrink-0">
            <button class="px-2 py-1 rounded text-xs bg-line/10 text-line hover:bg-line/20 transition-colors" @click="openEdit(t)">Editar</button>
            <button class="text-xs text-danger hover:text-danger/80 px-2 py-1" @click="confirmDelete(t)">Eliminar</button>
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
        <h2 class="text-lg font-semibold text-fg mb-4">{{ editingId ? 'Editar' : 'Nueva' }} categoría</h2>
        <div class="space-y-3">
          <AppInput v-model="form.name" label="Nombre" placeholder="Ej: Post-procesado" tooltip="El tipo de trabajo manual (Post-procesado, Empaque, Pintura…). Al cotizar aparece un campo de minutos para cada uno." :error="formErrors.name" />
          <AppInput v-model="form.display_order" label="Orden" tooltip="En qué posición aparece al cotizar: el número más bajo sale primero." type="number" placeholder="0" />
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
      v-if="deletingTaskType"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      @keydown.esc="deletingTaskType = null"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 class="text-lg font-semibold text-fg mb-2">Eliminar categoría</h2>
        <p class="text-sm text-line mb-4">
          ¿Eliminar <strong class="text-fg">{{ deletingTaskType.name }}</strong>?
          Las cotizaciones que ya usaron esta categoría conservan su historial.
        </p>
        <div class="flex gap-2">
          <AppButton variant="ghost" class="flex-1" @click="deletingTaskType = null">Cancelar</AppButton>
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
import { listLaborTaskTypes, createLaborTaskType, updateLaborTaskType, deleteLaborTaskType } from '../services/adminService'
import { useToast } from '@/composables/useToast'
import { extractErrorMessage } from '@/utils/errors'
import type { LaborTaskType } from '@/types'

const toast = useToast()

const taskTypes = ref<LaborTaskType[]>([])
const loading = ref(true)
const errorMessage = ref('')
const showForm = ref(false)
const saving = ref(false)
const deleting = ref(false)
const editingId = ref<string | null>(null)
const deletingTaskType = ref<LaborTaskType | null>(null)

const form = ref({ name: '', display_order: '0', is_active: true })
const formErrors = ref<Record<string, string>>({})

async function load() {
  taskTypes.value = await listLaborTaskTypes()
}

onMounted(async () => {
  try {
    await load()
  } catch {
    errorMessage.value = 'Error al cargar las categorías'
  } finally {
    loading.value = false
  }
})

function openCreate() {
  editingId.value = null
  form.value = { name: '', display_order: '0', is_active: true }
  formErrors.value = {}
  showForm.value = true
}

function openEdit(t: LaborTaskType) {
  editingId.value = t.id
  form.value = { name: t.name, display_order: String(t.display_order), is_active: t.is_active }
  formErrors.value = {}
  showForm.value = true
}

function confirmDelete(t: LaborTaskType) {
  deletingTaskType.value = t
}

function validate(): boolean {
  formErrors.value = {}
  if (!form.value.name.trim()) formErrors.value.name = 'Requerido'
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
      display_order: Number(form.value.display_order) || 0,
      is_active: form.value.is_active,
    }
    if (editingId.value) {
      await updateLaborTaskType(editingId.value, payload)
      toast.show('Categoría actualizada.')
    } else {
      await createLaborTaskType(payload)
      toast.show('Categoría creada.')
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
  if (!deletingTaskType.value) return
  deleting.value = true
  errorMessage.value = ''
  try {
    await deleteLaborTaskType(deletingTaskType.value.id)
    toast.show('Categoría eliminada.', 'info')
    deletingTaskType.value = null
    await load()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al eliminar')
    deletingTaskType.value = null
  } finally {
    deleting.value = false
  }
}
</script>

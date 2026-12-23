<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="mb-6">
      <h1 class="text-xl font-semibold text-fg">Gastos</h1>
      <p class="text-line text-sm mt-0.5">
        Lo que de verdad pagas (filamento, refacciones, insumos), para ver si tus tarifas de Configuración cubren lo que gastas.
      </p>
    </div>

    <AppAlert v-if="errorMessage" :message="errorMessage" variant="error" class="mb-4" />

    <div v-if="summary" class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
      <div class="bg-surface border border-line/20 rounded-xl p-4">
        <p class="flex items-center gap-1 text-xs text-line/70">
          Filamento comprado (6 meses)
          <InfoTooltip text="Suma de los gastos de categoría Filamento desde el inicio del mes de hace 5 meses." />
        </p>
        <p class="text-xl font-semibold text-fg mt-1">{{ formatMXN(summary.filament_spent) }}</p>
      </div>
      <div class="bg-surface border border-line/20 rounded-xl p-4">
        <p class="flex items-center gap-1 text-xs text-line/70">
          Material cobrado (6 meses)
          <InfoTooltip text="Costo de material de las cotizaciones de pedidos entregados en el mismo periodo, calculado con tu precio por kg de Configuración. No incluye ventas de existencia." />
        </p>
        <p class="text-xl font-semibold text-fg mt-1">{{ formatMXN(summary.material_charged) }}</p>
      </div>
      <div class="bg-surface border border-line/20 rounded-xl p-4">
        <p class="text-xs text-line/70">Diferencia</p>
        <p class="text-xl font-semibold mt-1" :class="materialGap > 0 ? 'text-danger' : 'text-success'">
          {{ formatMXN(Math.abs(materialGap)) }}
        </p>
        <p class="text-xs text-line/70 mt-1">{{ gapText }}</p>
      </div>
    </div>

    <div class="grid grid-cols-1 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] gap-6">
      <section aria-labelledby="expenses-list-title">
        <h2 id="expenses-list-title" class="text-sm font-semibold text-fg mb-3">Gastos registrados</h2>
        <div v-if="loading" class="space-y-2">
          <div v-for="i in 3" :key="i" class="h-14 bg-surface rounded-xl animate-pulse" />
        </div>
        <p v-else-if="!expenses.length" class="text-line text-sm bg-surface rounded-xl p-6 text-center">
          Aún no hay gastos. Registra tu próxima compra de filamento para empezar a comparar.
        </p>
        <template v-else>
          <ul v-if="summary?.by_month.length" class="flex flex-wrap gap-2 mb-3" aria-label="Gasto por mes">
            <li v-for="m in summary.by_month" :key="m.month" class="text-xs bg-surface border border-line/20 rounded-lg px-3 py-1.5 text-line">
              {{ monthLabel(m.month) }}: <span class="text-fg font-medium">{{ formatMXN(m.total) }}</span>
            </li>
          </ul>
          <ul class="space-y-2">
            <li v-for="e in expenses" :key="e.id" class="bg-surface border border-line/20 rounded-xl px-4 py-3 flex flex-wrap items-center gap-x-4 gap-y-1">
              <div class="flex-1 min-w-48">
                <p class="text-fg text-sm font-medium">{{ e.concept }}</p>
                <p class="text-line/70 text-xs">{{ CATEGORY_LABELS[e.category] }} · {{ dayLabel(e.spent_on) }}</p>
              </div>
              <p class="text-fg font-semibold">{{ formatMXN(e.amount) }}</p>
              <button type="button" class="px-2 py-1 text-xs rounded bg-red-100 text-red-700 hover:bg-red-200" :aria-label="`Eliminar gasto ${e.concept}`" @click="remove(e)">Eliminar</button>
            </li>
          </ul>
        </template>
      </section>

      <section class="bg-surface border border-line/20 rounded-xl p-4 self-start" aria-labelledby="expense-form-title">
        <h2 id="expense-form-title" class="text-sm font-semibold text-fg mb-3">Registrar gasto</h2>
        <div class="space-y-3">
          <div>
            <label for="expense-concept" class="block text-xs text-line mb-1">Concepto</label>
            <input id="expense-concept" v-model="form.concept" :class="inputCls" placeholder="Ej: PLA negro eSUN 1 kg" />
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label for="expense-category" class="block text-xs text-line mb-1">Categoría</label>
              <select id="expense-category" v-model="form.category" :class="inputCls">
                <option v-for="(label, value) in CATEGORY_LABELS" :key="value" :value="value">{{ label }}</option>
              </select>
            </div>
            <div>
              <label for="expense-amount" class="block text-xs text-line mb-1">Monto</label>
              <input id="expense-amount" v-model="form.amount" type="number" min="0" step="0.5" :class="inputCls" />
            </div>
          </div>
          <div>
            <label for="expense-date" class="block text-xs text-line mb-1">Fecha</label>
            <input id="expense-date" v-model="form.spent_on" type="date" :class="inputCls" />
          </div>
          <p v-if="formError" class="text-danger text-xs">{{ formError }}</p>
          <AppButton class="w-full" :loading="saving" @click="save">Registrar</AppButton>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import api from '@/services/api'
import AppAlert from '@/components/ui/AppAlert.vue'
import AppButton from '@/components/ui/AppButton.vue'
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { useToast } from '@/composables/useToast'
import { extractErrorMessage } from '@/utils/errors'
import { formatMXN } from '@/utils/formatters'

type Category = 'FILAMENT' | 'PARTS' | 'SUPPLIES' | 'OTHER'
interface Expense { id: string; spent_on: string; concept: string; category: Category; amount: string }
interface Summary { since: string; by_month: { month: string; total: string }[]; filament_spent: string; material_charged: string }

const CATEGORY_LABELS: Record<Category, string> = { FILAMENT: 'Filamento', PARTS: 'Refacciones', SUPPLIES: 'Insumos', OTHER: 'Otro' }

const toast = useToast()
const inputCls = 'w-full bg-ink border border-line/30 rounded-lg px-3 py-2 text-sm text-fg'
const today = () => new Date().toLocaleDateString('en-CA') // AAAA-MM-DD en la zona del equipo
const blank = () => ({ concept: '', category: 'FILAMENT' as Category, amount: '', spent_on: today() })

const expenses = ref<Expense[]>([])
const summary = ref<Summary | null>(null)
const loading = ref(true)
const errorMessage = ref('')
const form = ref(blank())
const saving = ref(false)
const formError = ref('')

// Positivo = compraste más filamento del que cobraste en cotizaciones.
const materialGap = computed(() => (summary.value ? Number(summary.value.filament_spent) - Number(summary.value.material_charged) : 0))
const gapText = computed(() => {
  if (!summary.value || Number(summary.value.filament_spent) === 0) return 'Registra tus compras de filamento para comparar.'
  if (materialGap.value > 0) return 'Compraste más de lo que cobraste: puede ser inventario guardado, piezas fallidas o un precio por kg bajo en Configuración.'
  return 'Lo cobrado cubre lo comprado.'
})

const dayLabel = (iso: string) => new Date(`${iso}T12:00:00`).toLocaleDateString('es-MX', { day: 'numeric', month: 'short', year: 'numeric' })
const monthLabel = (ym: string) => new Date(`${ym}-15T12:00:00`).toLocaleDateString('es-MX', { month: 'short', year: 'numeric' })

async function load() {
  try {
    const data = (await api.get('/admin/catalog/expenses/')).data.data
    expenses.value = data.expenses
    summary.value = data.summary
  } catch (err) {
    errorMessage.value = extractErrorMessage(err, 'No se pudieron cargar los gastos.')
  } finally {
    loading.value = false
  }
}

async function save() {
  if (saving.value) return
  if (!form.value.concept.trim()) { formError.value = 'Escribe qué compraste.'; return }
  if (!(Number(form.value.amount) > 0)) { formError.value = 'El monto debe ser mayor a $0.'; return }
  if (!form.value.spent_on) { formError.value = 'Pon la fecha de la compra.'; return }
  saving.value = true
  formError.value = ''
  try {
    await api.post('/admin/catalog/expenses/', { ...form.value, amount: Number(form.value.amount).toFixed(2) })
    toast.show('Gasto registrado.', 'success')
    form.value = blank()
    await load()
  } catch (err) {
    formError.value = extractErrorMessage(err, 'No se pudo guardar el gasto.')
  } finally {
    saving.value = false
  }
}

async function remove(e: Expense) {
  if (!confirm(`¿Eliminar el gasto "${e.concept}"?`)) return
  try {
    await api.delete(`/admin/catalog/expenses/${e.id}/`)
    await load()
  } catch (err) {
    toast.show(extractErrorMessage(err, 'No se pudo eliminar el gasto.'), 'error')
  }
}

onMounted(load)
</script>

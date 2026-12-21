<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="mb-6">
      <RouterLink to="/admin/orders" class="text-sm text-line hover:text-fg flex items-center gap-1 mb-3 w-fit">
        ← Pedidos
      </RouterLink>
      <h1 class="text-xl font-semibold text-fg">Crear pedido (admin)</h1>
      <p class="text-line text-sm mt-0.5">Crea un pedido a nombre de un cliente</p>
    </div>

    <form @submit.prevent="handleCreate" class="space-y-5">
      <!-- Selección de cliente -->
      <AppCard>
        <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-4">Cliente <InfoTooltip text="Para quién es el pedido. 'Cliente existente' busca entre los que ya tienes; 'Cliente nuevo' lo da de alta al guardar." /></h2>

        <div class="flex rounded-lg border border-line/20 overflow-hidden text-sm mb-4 w-fit">
          <button
            type="button"
            :class="customerMode === 'existing' ? 'bg-brand text-accent-ink' : 'bg-surface text-line'"
            class="px-4 py-1.5"
            @click="setCustomerMode('existing')"
          >Cliente existente</button>
          <button
            type="button"
            :class="customerMode === 'new' ? 'bg-brand text-accent-ink' : 'bg-surface text-line'"
            class="px-4 py-1.5"
            @click="setCustomerMode('new')"
          >Cliente nuevo</button>
        </div>

        <div v-if="customerMode === 'existing'" class="space-y-3">
          <AppInput
            v-model="customerSearch"
            label="Buscar por nombre" tooltip="Escribe el nombre o teléfono de un cliente que ya registraste y elígelo de la lista."
            placeholder="Ej: María López"
            :disabled="loading"
            @keyup="searchCustomers"
          />
          <div v-if="searching" class="text-xs text-line/70">Buscando...</div>
          <div v-if="customerResults.length && !selectedCustomer" class="space-y-1">
            <button
              v-for="c in customerResults"
              :key="c.id"
              type="button"
              class="w-full text-left rounded-lg border border-line/20 hover:border-brand px-3 py-2 text-sm transition-colors"
              @click="selectCustomer(c)"
            >
              <span class="text-fg">{{ c.first_name }} {{ c.last_name }}</span>
              <span class="text-line/70 ml-2">{{ c.phone }}</span>
            </button>
          </div>
          <div v-if="selectedCustomer" class="flex items-center gap-3 rounded-lg border border-brand/50 bg-brand/10 px-3 py-2">
            <div class="flex-1 text-sm">
              <span class="text-brand font-medium">{{ selectedCustomer.first_name }} {{ selectedCustomer.last_name }}</span>
              <span class="text-line ml-2">{{ selectedCustomer.phone }}</span>
            </div>
            <button type="button" class="text-line hover:text-danger text-xs" @click="clearCustomer">Cambiar</button>
          </div>
          <p v-if="errors.customer_id" class="text-danger text-xs">{{ errors.customer_id }}</p>
        </div>

        <div v-else class="space-y-3">
          <p class="text-xs text-line/70">
            Se crea una cuenta a su nombre (sin contraseña, inicia sesión con OTP por WhatsApp como cualquier cliente) para que pueda darle seguimiento a su pedido.
          </p>
          <div class="grid grid-cols-2 gap-3">
            <AppInput v-model="newCustomer.first_name" label="Nombre" placeholder="María" tooltip="Nombre del cliente nuevo. Se crea su ficha al guardar el pedido." :disabled="loading" :error="errors.customer_first_name" />
            <AppInput v-model="newCustomer.last_name" label="Apellido (opcional)" tooltip="Ayuda a distinguir clientes con el mismo nombre. Sale en el PDF y en el nombre del archivo." placeholder="López" :disabled="loading" />
          </div>
          <AppInput v-model="newCustomer.phone" label="Teléfono" placeholder="Ej: 9611234567 (el +52 se agrega solo)" tooltip="Su WhatsApp a 10 dígitos. Sirve para el botón 'Enviar por WhatsApp' y sale en el PDF." :disabled="loading" :error="errors.customer_phone" />
        </div>
      </AppCard>

      <!-- Información del pedido -->
      <AppCard>
        <h2 class="text-sm font-medium text-line mb-4">Información del pedido</h2>
        <div class="space-y-4">
          <AppInput v-model="form.title" label="Título" tooltip="Nombre corto del trabajo. Sale en el PDF como concepto y en el nombre del archivo (ej. 2026-11-22_MariaLopez_Figura-Anime)." placeholder="Ej: Figura personalizada de anime" :error="errors.title" :disabled="loading" />
          <div>
            <label class="flex items-center gap-1 text-sm font-medium text-line mb-1.5">Descripción <span class="text-line/70 font-normal">(opcional)</span> <InfoTooltip text="Detalles de lo que quiere el cliente: medidas, acabado, para cuándo, etc." /></label>
            <textarea
              v-model="form.description"
              rows="2"
              placeholder="Notas adicionales del cliente..."
              :disabled="loading"
              class="w-full rounded-lg bg-surface border border-line/20 text-fg placeholder-line/50 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand focus:border-brand disabled:opacity-50 resize-none"
            />
          </div>
          <div class="grid grid-cols-2 gap-4">
            <AppInput v-model="form.color" label="Color deseado" tooltip="El color que pidió el cliente, para que lo tengas a la mano al imprimir." placeholder="Ej: Negro" :disabled="loading" />
            <AppInput v-model="form.quantity" label="Cantidad" tooltip="Cuántas piezas pidió el cliente." type="number" placeholder="1" min="1" :error="errors.quantity" :disabled="loading" />
          </div>
        </div>
      </AppCard>

      <!-- Tipo de solicitud -->
      <AppCard>
        <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-4">Tipo de solicitud <InfoTooltip text="Por referencia: te manda fotos de lo que quiere. Archivo 3D: ya tiene el archivo y te lo manda por WhatsApp. Enlace web: el modelo está en una página de internet." /></h2>
        <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <button
            v-for="opt in requestTypes"
            :key="opt.value"
            type="button"
            :disabled="loading"
            :class="[
              'rounded-lg border p-3 text-left transition-colors',
              form.request_type === opt.value
                ? 'border-brand bg-brand/10 text-brand'
                : 'border-line/20 hover:border-line/30 text-line',
            ]"
            @click="form.request_type = opt.value"
          >
            <p class="font-medium text-sm">{{ opt.label }}</p>
            <p class="text-xs text-line/70 mt-0.5">{{ opt.desc }}</p>
          </button>
        </div>

        <!-- Archivos de referencia (imágenes) -->
        <div v-if="form.request_type === 'REFERENCE'" class="mt-4 space-y-2">
          <label for="adminordercreate-imagenes-de-referencia-jpg-png" class="flex items-center gap-1 text-xs text-line">Imágenes de referencia (JPG, PNG, WEBP) <InfoTooltip text="Fotos de lo que quiere el cliente. Se guardan con el pedido para que las veas al cotizar e imprimir." /></label>
          <input id="adminordercreate-imagenes-de-referencia-jpg-png" type="file" accept="image/*" multiple ref="fileInputRef" class="hidden" @change="handleFilesSelected" />
          <AppButton type="button" size="sm" variant="secondary" :disabled="loading" @click="(fileInputRef as HTMLInputElement)?.click()">
            + Agregar imágenes
          </AppButton>
          <ul v-if="selectedFiles.length" class="space-y-1 mt-2">
            <li v-for="(f, i) in selectedFiles" :key="i" class="flex items-center gap-2 text-sm text-line">
              <span class="truncate flex-1">{{ f.name }}</span>
              <button type="button" class="text-danger shrink-0 hover:text-danger/80" aria-label="Quitar archivo" @click="removeFile(i)">✕</button>
            </li>
          </ul>
        </div>

        <!-- Archivos 3D -->
        <div v-if="form.request_type === 'PRINTABLE_FILE'" class="mt-4">
          <div class="rounded-lg border border-yellow-300 bg-yellow-100 px-3 py-2 text-xs text-yellow-700">
            El archivo no se sube aquí — el cliente te lo manda por WhatsApp.
          </div>
        </div>

        <!-- Enlace web -->
        <div v-if="form.request_type === 'WEB_MODEL'" class="mt-4 space-y-3">
          <AppInput
            v-model="webModelUrl"
            label="URL del modelo" tooltip="El enlace donde está el modelo (MakerWorld, Printables, Thingiverse…). Si es de pago, la licencia corre por cuenta del cliente."
            placeholder="https://makerworld.com/models/12345"
            type="url"
            :error="errors.webModelUrl"
            :disabled="loading"
          />
          <AppInput
            v-model="webModelName"
            label="Nombre del modelo" tooltip="Cómo se llama el modelo en esa página, para identificarlo rápido."
            placeholder="Ej: Yoda Mini"
            :error="errors.webModelName"
            :disabled="loading"
          />
          <div class="rounded-lg border border-yellow-800 bg-yellow-900/40 px-3 py-2 text-xs text-yellow-300">
            Si el modelo es de pago, el costo de la licencia corre por cuenta del cliente.
          </div>
        </div>
      </AppCard>

      <!-- Prioridad y entrega -->
      <AppCard>
        <h2 class="text-sm font-medium text-line mb-4">Prioridad y entrega</h2>
        <div class="space-y-4">
          <div>
            <label class="flex items-center gap-1 text-sm font-medium text-line mb-2">Prioridad <InfoTooltip text="Normal: 5 a 7 días hábiles. Urgente: 2 a 3 días y cuesta más. Express: 1 a 2 días y cuesta todavía más. Los multiplicadores están en Configuración." /></label>
            <div class="flex gap-2">
              <button
                v-for="opt in priorities"
                :key="opt.value"
                type="button"
                :disabled="loading"
                :class="[
                  'flex-1 rounded-lg border py-2 text-xs font-medium transition-colors',
                  form.priority === opt.value
                    ? 'border-brand bg-brand/10 text-brand'
                    : 'border-line/20 hover:border-line/30 text-line',
                ]"
                @click="form.priority = opt.value"
              >
                {{ opt.label }}
              </button>
            </div>
          </div>

          <div>
            <label class="flex items-center gap-1 text-sm font-medium text-line mb-2">Método de entrega <InfoTooltip text="Recolección personal: se ven en un punto acordado. Envío a domicilio: se manda por paquetería y después capturas su dirección." /></label>
            <div class="grid grid-cols-2 gap-3">
              <button
                v-for="opt in deliveryMethods"
                :key="opt.value"
                type="button"
                :disabled="loading"
                :class="[
                  'rounded-lg border p-3 text-left transition-colors',
                  form.delivery_method === opt.value
                    ? 'border-brand bg-brand/10 text-brand'
                    : 'border-line/20 hover:border-line/30 text-line',
                ]"
                @click="form.delivery_method = opt.value"
              >
                <p class="font-medium text-sm">{{ opt.label }}</p>
                <p class="text-xs text-line/70 mt-0.5">{{ opt.desc }}</p>
              </button>
            </div>
          </div>
        </div>
      </AppCard>

      <AppAlert :message="errorMessage" />
      <div class="relative group/submit">
        <AppButton type="submit" size="lg" class="w-full" :loading="loading" :disabled="!canSubmitCustomer">
          Crear pedido
        </AppButton>
        <div v-if="!canSubmitCustomer" class="sm:absolute sm:bottom-full sm:left-1/2 sm:-translate-x-1/2 sm:mb-1 sm:w-56 text-xs text-center bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 mt-1 sm:mt-0 sm:hidden sm:group-hover/submit:block sm:z-10">
          {{ customerMode === 'existing' ? 'Busca y selecciona un cliente primero.' : 'Captura nombre y teléfono del cliente nuevo.' }}
        </div>
      </div>
    </form>
  </div>
</template>

<script setup lang="ts">
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { ref, reactive, computed, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppCard from '@/components/ui/AppCard.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import { createAdminOrder, listAdminUsers } from '../services/adminService'
import { uploadOrderFile, addWebModelLink } from '@/modules/orders/services/orderService'
import { useToast } from '@/composables/useToast'
import type { AdminUser } from '@/types'

const router = useRouter()
const toast = useToast()
const loading = ref(false)
const errorMessage = ref('')
const errors = ref<Record<string, string>>({})

const form = reactive({
  title: '',
  description: '',
  color: '',
  quantity: '1',
  request_type: 'REFERENCE',
  priority: 'NORMAL',
  delivery_method: 'PICKUP',
})

const customerMode = ref<'existing' | 'new'>('existing')
const customerSearch = ref('')
const customerResults = ref<AdminUser[]>([])
const selectedCustomer = ref<AdminUser | null>(null)
const searching = ref(false)
let searchTimeout: ReturnType<typeof setTimeout> | null = null
const newCustomer = reactive({ first_name: '', last_name: '', phone: '' })

function setCustomerMode(mode: 'existing' | 'new') {
  customerMode.value = mode
  errors.value.customer_id = ''
  errors.value.customer_first_name = ''
  errors.value.customer_phone = ''
}

const canSubmitCustomer = computed(() =>
  customerMode.value === 'existing'
    ? !!selectedCustomer.value
    : !!newCustomer.first_name.trim() && !!newCustomer.phone.trim()
)

const selectedFiles = ref<File[]>([])
const fileInputRef = ref<HTMLInputElement | null>(null)
const webModelUrl = ref('')
const webModelName = ref('')

watch(() => form.request_type, () => {
  selectedFiles.value = []
  webModelUrl.value = ''
  webModelName.value = ''
})

function handleFilesSelected(event: Event) {
  const files = (event.target as HTMLInputElement).files
  if (!files) return
  selectedFiles.value = [...selectedFiles.value, ...Array.from(files)]
  if (fileInputRef.value) fileInputRef.value.value = ''
}

function removeFile(index: number) {
  selectedFiles.value.splice(index, 1)
}

function searchCustomers() {
  if (selectedCustomer.value) return
  if (searchTimeout) clearTimeout(searchTimeout)
  const q = customerSearch.value.trim()
  if (q.length < 3) {
    customerResults.value = []
    return
  }
  searchTimeout = setTimeout(async () => {
    searching.value = true
    try {
      const res = await listAdminUsers({ page: 1, page_size: 10, search: q })
      customerResults.value = res.results
    } catch {
      customerResults.value = []
    } finally {
      searching.value = false
    }
  }, 300)
}

function selectCustomer(c: AdminUser) {
  selectedCustomer.value = c
  customerSearch.value = `${c.first_name} ${c.last_name}`.trim()
  customerResults.value = []
}

function clearCustomer() {
  selectedCustomer.value = null
  customerSearch.value = ''
  customerResults.value = []
}

const requestTypes = [
  { value: 'REFERENCE', label: 'Por referencia', desc: 'El cliente trae fotos o imágenes' },
  { value: 'PRINTABLE_FILE', label: 'Archivo 3D', desc: 'El cliente tiene un STL, OBJ o 3MF' },
  { value: 'WEB_MODEL', label: 'Enlace web', desc: 'Modelo de MakerWorld, Thingiverse, etc.' },
]

const priorities = [
  { value: 'NORMAL', label: 'Normal' },
  { value: 'URGENT', label: 'Urgente +30%' },
  { value: 'EXPRESS', label: 'Express +50%' },
]

const deliveryMethods = [
  { value: 'PICKUP', label: 'Recolección personal', desc: 'El cliente pasa a recoger' },
  { value: 'SHIPPING', label: 'Envío a domicilio', desc: 'Se envía a su dirección' },
]

async function handleCreate() {
  // El :disabled del botón no alcanza a pintarse entre dos clics muy
  // seguidos — sin este guard, ambas invocaciones corren la validación y
  // llegan a crear el pedido por separado, duplicándolo.
  if (loading.value) return
  errorMessage.value = ''
  errors.value = {}

  if (customerMode.value === 'existing') {
    if (!selectedCustomer.value) {
      errors.value.customer_id = 'Selecciona un cliente'
      return
    }
  } else {
    if (!newCustomer.first_name.trim()) {
      errors.value.customer_first_name = 'Requerido'
    }
    if (!newCustomer.phone.trim()) {
      errors.value.customer_phone = 'Requerido'
    }
    if (Object.keys(errors.value).length) return
  }
  if (!form.title.trim()) {
    errors.value.title = 'El título es obligatorio'
    return
  }
  if (Number(form.quantity) < 1) {
    errors.value.quantity = 'La cantidad mínima es 1'
    return
  }
  if (form.request_type === 'WEB_MODEL') {
    if (!webModelUrl.value.trim()) {
      errors.value.webModelUrl = 'La URL del modelo es obligatoria'
    }
    if (!webModelName.value.trim()) {
      errors.value.webModelName = 'El nombre del modelo es obligatorio'
    }
    if (Object.keys(errors.value).length) return
  }

  loading.value = true
  let createdOrderId: string | null = null
  try {
    const customerPayload = customerMode.value === 'existing'
      ? { customer_id: selectedCustomer.value!.id }
      : {
          customer_phone: newCustomer.phone.trim(),
          customer_first_name: newCustomer.first_name.trim(),
          customer_last_name: newCustomer.last_name.trim(),
        }
    const result = await createAdminOrder({
      ...customerPayload,
      request_type: form.request_type,
      title: form.title,
      description: form.description,
      color: form.color,
      quantity: Number(form.quantity),
      priority: form.priority,
      delivery_method: form.delivery_method,
    })
    createdOrderId = result.id
  } catch (err: any) {
    const data = err.response?.data
    if (data?.errors) {
      errors.value = Object.fromEntries(
        Object.entries(data.errors).map(([k, v]) => [k, Array.isArray(v) ? v[0] : String(v)])
      )
    } else {
      errorMessage.value = data?.message ?? 'Error al crear el pedido'
    }
    loading.value = false
    return
  }

  // El pedido ya existe en este punto — un fallo de aquí en adelante no debe
  // dejar al admin creyendo que nada pasó ni invitarlo a reintentar y
  // duplicar el pedido. Se navega al detalle, donde puede volver a subir el
  // archivo/enlace.
  try {
    if (form.request_type === 'WEB_MODEL') {
      await addWebModelLink(createdOrderId, webModelUrl.value.trim(), webModelName.value.trim())
    } else if (selectedFiles.value.length) {
      const fileType = form.request_type === 'REFERENCE' ? 'IMAGE' : 'STL'
      await Promise.all(selectedFiles.value.map(f => uploadOrderFile(createdOrderId!, f, fileType)))
    }
  } catch {
    toast.show('El pedido se creó, pero no se pudo subir el archivo/enlace. Puedes volver a intentarlo desde el detalle del pedido.', 'error')
  }
  loading.value = false
  router.push(`/admin/orders/${createdOrderId}`)
}
</script>

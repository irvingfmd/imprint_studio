<template>
  <div class="min-h-screen bg-ink flex">
    <!-- Fondo oscuro al abrir el menú en móvil -->
    <div
      v-if="mobileOpen"
      class="fixed inset-0 bg-black/60 z-30 md:hidden"
      @click="mobileOpen = false"
    ></div>

    <!-- Sidebar -->
    <aside
      aria-label="Menú principal"
      :class="[
        'fixed inset-y-0 left-0 z-40 w-60 bg-ink border-r border-fg/10 flex flex-col transition-transform duration-200',
        mobileOpen ? 'translate-x-0' : '-translate-x-full',
        'md:translate-x-0 md:static md:shrink-0',
        collapsed ? 'md:w-16' : 'md:w-60',
      ]"
    >
      <!-- Logo + toggle -->
      <div class="flex items-center gap-3 px-3 py-4 border-b border-fg/10" :class="collapsed ? 'justify-center' : 'px-4'">
        <img src="/icons/icon-192.png" alt="Tonko" class="w-8 h-8 rounded-lg shrink-0" />
        <span v-if="!collapsed" class="font-brand font-bold text-fg text-lg uppercase tracking-wide">Tonko</span>
        <button
          v-if="!collapsed"
          @click="collapsed = true"
          class="ml-auto hidden md:block text-fg/55 hover:text-fg/80 transition-colors"
          title="Colapsar menú"
        >
          <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" /></svg>
        </button>
        <button
          @click="mobileOpen = false"
          class="ml-auto md:hidden text-fg/55 hover:text-fg/80 transition-colors"
          aria-label="Cerrar menú"
        >
          <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
        </button>
      </div>

      <!-- Botón expandir (colapsado, solo escritorio) -->
      <button
        v-if="collapsed"
        @click="collapsed = false"
        class="mx-auto mt-2 hidden md:block text-fg/55 hover:text-fg/80 transition-colors"
        title="Expandir menú"
      >
        <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 5l7 7-7 7M5 5l7 7-7 7" /></svg>
      </button>

      <!-- Navegación -->
      <nav class="flex-1 px-2 py-3 space-y-1 overflow-y-auto">
        <!-- Principal -->
        <SidebarSection v-if="!collapsed" label="Principal" />
        <SidebarLink to="/admin/dashboard" :collapsed="collapsed" :active="$route.path === '/admin/dashboard'" label="Dashboard">
          <template #icon><IconChart /></template>
        </SidebarLink>
        <SidebarLink to="/admin/expenses" :collapsed="collapsed" :active="$route.path.startsWith('/admin/expenses')" label="Gastos">
          <template #icon><IconTicket /></template>
        </SidebarLink>
        <SidebarLink to="/admin/orders" :collapsed="collapsed" :active="$route.path.startsWith('/admin/orders')" label="Pedidos">
          <template #icon><IconPackage /></template>
        </SidebarLink>
        <SidebarLink to="/admin/quick-quote" :collapsed="collapsed" :active="$route.path === '/admin/quick-quote'" label="Cotización rápida">
          <template #icon><IconBolt /></template>
        </SidebarLink>
        <SidebarLink to="/admin/production" :collapsed="collapsed" :active="$route.path === '/admin/production'" label="Producción">
          <template #icon><IconCalendar /></template>
        </SidebarLink>

        <!-- Finanzas -->
        <SidebarSection v-if="!collapsed" label="Finanzas" />
        <SidebarLink to="/admin/payments" :collapsed="collapsed" :active="$route.path.startsWith('/admin/payments')" label="Pagos">
          <template #icon><IconCreditCard /></template>
        </SidebarLink>
        <SidebarLink to="/admin/discounts" :collapsed="collapsed" :active="$route.path.startsWith('/admin/discounts')" label="Descuentos">
          <template #icon><IconTag /></template>
        </SidebarLink>
        <SidebarLink to="/admin/reports/profitability" :collapsed="collapsed" :active="$route.path.startsWith('/admin/reports')" label="Rentabilidad">
          <template #icon><IconChart /></template>
        </SidebarLink>

        <!-- Catálogo de productos por temporada -->
        <SidebarSection v-if="!collapsed" label="Catálogo" />
        <SidebarLink to="/admin/catalog" :collapsed="collapsed" :active="$route.path.startsWith('/admin/catalog')" label="Productos de temporada">
          <template #icon><IconArchiveBox /></template>
        </SidebarLink>
        <SidebarLink to="/admin/market-ceilings" :collapsed="collapsed" :active="$route.path.startsWith('/admin/market-ceilings')" label="Techos de mercado">
          <template #icon><IconTrendingDown /></template>
        </SidebarLink>
        <SidebarLink to="/admin/model-generator" :collapsed="collapsed" :active="$route.path.startsWith('/admin/model-generator')" label="Generar modelo 3D">
          <template #icon><IconPackage /></template>
        </SidebarLink>

        <!-- Recursos del taller -->
        <SidebarSection v-if="!collapsed" label="Recursos" />
        <SidebarLink to="/admin/printers" :collapsed="collapsed" :active="$route.path.startsWith('/admin/printers')" label="Impresoras">
          <template #icon><IconPrinter /></template>
        </SidebarLink>
        <SidebarLink to="/admin/materials" :collapsed="collapsed" :active="$route.path.startsWith('/admin/materials')" label="Materiales">
          <template #icon><IconBeaker /></template>
        </SidebarLink>
        <SidebarLink to="/admin/labor-task-types" :collapsed="collapsed" :active="$route.path.startsWith('/admin/labor-task-types')" label="Mano de obra">
          <template #icon><IconClock /></template>
        </SidebarLink>

        <!-- Sistema -->
        <SidebarSection v-if="!collapsed" label="Sistema" />
        <SidebarLink to="/admin/users" :collapsed="collapsed" :active="$route.path.startsWith('/admin/users')" label="Usuarios">
          <template #icon><IconUsers /></template>
        </SidebarLink>
        <SidebarLink to="/admin/config" :collapsed="collapsed" :active="$route.path.startsWith('/admin/config')" label="Configuración">
          <template #icon><IconSettings /></template>
        </SidebarLink>
        <SidebarLink to="/faq" :collapsed="collapsed" :active="$route.path === '/faq'" label="Preguntas frecuentes">
          <template #icon><IconHelp /></template>
        </SidebarLink>
      </nav>

      <!-- Usuario -->
      <div class="px-2 py-3 border-t border-fg/10">
        <div :class="['flex items-center gap-2 px-2 py-2 rounded-lg', collapsed ? 'justify-center' : '']">
          <div class="w-8 h-8 rounded-full bg-brand/20 flex items-center justify-center text-brand text-xs font-medium shrink-0">
            {{ initials }}
          </div>
          <template v-if="!collapsed">
            <div class="flex-1 min-w-0">
              <p class="text-sm font-medium text-fg truncate">{{ fullName }}</p>
              <p class="text-xs text-fg/55">Admin</p>
            </div>
            <div class="flex items-center gap-1.5">
              <button
                v-if="pushSupported"
                @click="handleTogglePush"
                :disabled="togglingPush"
                :class="pushSubscribed ? 'text-brand hover:text-brand/80' : 'text-fg/55 hover:text-fg/80'"
                class="transition-colors disabled:opacity-50"
                :title="pushSubscribed ? 'Notificaciones push activadas — clic para desactivar' : 'Activar notificaciones push'"
              >
                <IconBell class="w-4 h-4" />
              </button>
            </div>
          </template>
        </div>
      </div>
    </aside>

    <!-- Contenido principal -->
    <main class="flex-1 overflow-auto bg-cream min-w-0">
      <!-- Barra superior solo en móvil -->
      <div class="md:hidden sticky top-0 z-20 flex items-center gap-3 bg-ink px-4 py-3 border-b border-fg/10">
        <button @click="mobileOpen = true" class="text-fg/70 hover:text-fg transition-colors" aria-label="Abrir menú">
          <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" /></svg>
        </button>
        <span class="font-brand font-bold text-fg text-lg uppercase tracking-wide">Tonko</span>
      </div>
      <RouterView />
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, h } from 'vue'
import { getBusinessConfig } from '@/modules/admin/services/adminService'
import { setMinimums } from '@/utils/pricingRules'
import { useRoute, RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/authStore'
import { getMe } from '@/modules/auth/services/authService'
import { IconTrendingDown,
  IconTicket,
  IconChart,
  IconPackage,
  IconBolt,
  IconCalendar,
  IconCreditCard,
  IconTag,
  IconPrinter,
  IconBeaker,
  IconArchiveBox,
  IconClock,
  IconUsers,
  IconSettings,
  IconHelp,
  IconBell,
} from '@/components/ui/icons'
import { usePushNotifications } from '@/composables/usePushNotifications'
import { useToast } from '@/composables/useToast'

const auth = useAuthStore()
const route = useRoute()
const collapsed = ref(false)
const mobileOpen = ref(false)

// Cierra el menú móvil al navegar a otra pantalla.
watch(() => route.path, () => { mobileOpen.value = false })

const fullName = computed(() => {
  if (!auth.user) return '...'
  return `${auth.user.first_name} ${auth.user.last_name}`.trim()
})

const initials = computed(() => {
  if (!auth.user) return '?'
  return `${auth.user.first_name[0] ?? ''}${auth.user.last_name[0] ?? ''}`.toUpperCase()
})

const toast = useToast()
const { isSubscribed: pushSubscribed, isSupported: pushSupported, checkSubscription, subscribe, unsubscribe } = usePushNotifications()
const togglingPush = ref(false)

async function handleTogglePush() {
  togglingPush.value = true
  try {
    if (pushSubscribed.value) {
      await unsubscribe()
      toast.show('Notificaciones push desactivadas.')
    } else {
      await subscribe()
      toast.show('¡Notificaciones push activadas!')
    }
  } catch (err: any) {
    toast.show(err.message ?? 'No se pudo cambiar el estado de las notificaciones.', 'error')
  } finally {
    togglingPush.value = false
  }
}

onMounted(async () => {
  try {
    auth.setUser(await getMe())
  } catch {
    // Sin usuario el sidebar muestra "..."; el resto de la app sigue funcionando.
  }
  checkSubscription()
  // Si falla, los avisos usan los mínimos de la regla (30/h y $100).
  getBusinessConfig().then(setMinimums).catch(() => {})
})

// --- Componentes inline del sidebar ---

const SidebarLink = {
  props: { to: String, collapsed: Boolean, active: Boolean, label: String },
  setup(props: any, { slots }: any) {
    return () => h(RouterLink, {
      to: props.to,
      class: [
        'flex items-center gap-2.5 rounded-lg text-sm transition-colors',
        props.collapsed ? 'justify-center px-2 py-2' : 'px-3 py-2',
        props.active ? 'bg-brand/15 border-l-2 border-brand text-fg' : 'text-fg/50 hover:text-fg/90 hover:bg-fg/5 border-l-2 border-transparent',
      ],
      title: props.collapsed ? props.label : undefined,
    }, {
      default: () => [
        h('span', { class: 'w-5 h-5 shrink-0 flex items-center justify-center' }, slots.icon?.()),
        !props.collapsed ? h('span', { class: 'truncate' }, props.label) : null,
      ],
    })
  },
}

const SidebarSection = {
  props: { label: String },
  setup(props: any) {
    return () => h('p', { class: 'text-[10px] font-semibold text-fg/55 uppercase tracking-wider px-3 pt-4 pb-1' }, props.label)
  },
}

</script>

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
      :class="[
        'fixed inset-y-0 left-0 z-40 w-60 bg-ink border-r border-white/10 flex flex-col transition-transform duration-200',
        mobileOpen ? 'translate-x-0' : '-translate-x-full',
        'md:translate-x-0 md:static md:shrink-0',
        collapsed ? 'md:w-16' : 'md:w-60',
      ]"
    >
      <!-- Logo + toggle -->
      <div class="flex items-center gap-3 px-3 py-4 border-b border-white/10" :class="collapsed ? 'justify-center' : 'px-4'">
        <div class="w-8 h-8 rounded-lg bg-brand flex items-center justify-center shrink-0">
          <svg class="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
          </svg>
        </div>
        <span v-if="!collapsed" class="font-semibold text-white text-sm uppercase tracking-wide">Imprint Studio</span>
        <button
          v-if="!collapsed"
          @click="collapsed = true"
          class="ml-auto hidden md:block text-white/40 hover:text-white/80 transition-colors"
          title="Colapsar menú"
        >
          <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" /></svg>
        </button>
        <button
          @click="mobileOpen = false"
          class="ml-auto md:hidden text-white/40 hover:text-white/80 transition-colors"
          aria-label="Cerrar menú"
        >
          <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
        </button>
      </div>

      <!-- Botón expandir (colapsado, solo escritorio) -->
      <button
        v-if="collapsed"
        @click="collapsed = false"
        class="mx-auto mt-2 hidden md:block text-white/40 hover:text-white/80 transition-colors"
        title="Expandir menú"
      >
        <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 5l7 7-7 7M5 5l7 7-7 7" /></svg>
      </button>

      <!-- Navegación -->
      <nav class="flex-1 px-2 py-3 space-y-1 overflow-y-auto">
        <!-- Links de cliente -->
        <template v-if="!auth.isAdmin">
          <SidebarLink to="/orders" :collapsed="collapsed" :active="$route.path.startsWith('/orders')" label="Mis pedidos">
            <template #icon><IconPackage /></template>
          </SidebarLink>
          <SidebarLink to="/faq" :collapsed="collapsed" :active="$route.path === '/faq'" label="Preguntas frecuentes">
            <template #icon><IconHelp /></template>
          </SidebarLink>
        </template>

        <!-- Links de admin -->
        <template v-else>
          <!-- Principal -->
          <SidebarSection v-if="!collapsed" label="Principal" />
          <SidebarLink to="/admin/dashboard" :collapsed="collapsed" :active="$route.path === '/admin/dashboard'" label="Dashboard">
            <template #icon><IconChart /></template>
          </SidebarLink>
          <SidebarLink to="/admin/orders" :collapsed="collapsed" :active="$route.path.startsWith('/admin/orders')" label="Pedidos">
            <template #icon><IconPackage /></template>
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

          <!-- Catálogo -->
          <SidebarSection v-if="!collapsed" label="Catálogo" />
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
        </template>
      </nav>

      <!-- Usuario -->
      <div class="px-2 py-3 border-t border-white/10">
        <div :class="['flex items-center gap-2 px-2 py-2 rounded-lg', collapsed ? 'justify-center' : '']">
          <div class="w-8 h-8 rounded-full bg-brand/20 flex items-center justify-center text-brand text-xs font-medium shrink-0">
            {{ initials }}
          </div>
          <template v-if="!collapsed">
            <div class="flex-1 min-w-0">
              <p class="text-sm font-medium text-white truncate">{{ fullName }}</p>
              <p class="text-xs text-white/40">{{ auth.isAdmin ? 'Admin' : 'Cliente' }}</p>
            </div>
            <div class="flex items-center gap-1.5">
              <LanguageSwitcher />
              <button @click="handleLogout" class="text-white/40 hover:text-white/80 transition-colors" title="Cerrar sesión">
                <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                    d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                </svg>
              </button>
            </div>
          </template>
        </div>
        <button
          v-if="collapsed"
          @click="handleLogout"
          class="w-full mt-1 flex justify-center text-white/40 hover:text-white/80 transition-colors py-1"
          title="Cerrar sesión"
        >
          <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
          </svg>
        </button>
      </div>
    </aside>

    <!-- Contenido principal -->
    <main class="flex-1 overflow-auto bg-cream min-w-0">
      <!-- Barra superior solo en móvil -->
      <div class="md:hidden sticky top-0 z-20 flex items-center gap-3 bg-ink px-4 py-3 border-b border-white/10">
        <button @click="mobileOpen = true" class="text-white/70 hover:text-white transition-colors" aria-label="Abrir menú">
          <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" /></svg>
        </button>
        <span class="font-semibold text-white text-sm uppercase tracking-wide">Imprint Studio</span>
      </div>
      <RouterView />
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, h } from 'vue'
import { useRouter, useRoute, RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/authStore'
import LanguageSwitcher from '@/components/ui/LanguageSwitcher.vue'
import { getMe } from '@/modules/auth/services/authService'
import {
  IconChart,
  IconPackage,
  IconCalendar,
  IconCreditCard,
  IconTag,
  IconPrinter,
  IconBeaker,
  IconClock,
  IconUsers,
  IconSettings,
  IconHelp,
} from '@/components/ui/icons'

const auth = useAuthStore()
const router = useRouter()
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

async function handleLogout() {
  await auth.logout()
  router.push('/login')
}

onMounted(async () => {
  if (auth.isAuthenticated && !auth.user) {
    try {
      const user = await getMe()
      auth.setUser(user)
    } catch {
      await auth.logout()
      router.push('/login')
    }
  }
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
        props.active ? 'bg-brand/15 border-l-2 border-brand text-white' : 'text-white/50 hover:text-white/90 hover:bg-white/5 border-l-2 border-transparent',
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
    return () => h('p', { class: 'text-[10px] font-semibold text-white/30 uppercase tracking-wider px-3 pt-4 pb-1' }, props.label)
  },
}

</script>

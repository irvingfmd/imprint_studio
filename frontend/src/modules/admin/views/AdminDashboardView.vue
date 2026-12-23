<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="mb-6">
      <h1 class="text-xl font-semibold text-fg">Dashboard</h1>
      <p class="text-line text-sm mt-0.5">Resumen operativo del negocio</p>
    </div>

    <!-- Próxima fecha comercial (catálogo de temporada) -->
    <RouterLink
      v-if="nextSeason"
      to="/admin/catalog"
      class="flex flex-wrap items-center justify-between gap-3 mb-6 bg-surface border border-line/20 rounded-xl px-4 py-3 hover:border-brand transition-colors"
    >
      <div>
        <p class="text-fg text-sm font-medium">{{ nextSeason.label }} en {{ nextSeason.days_left }} días</p>
        <p :class="nextSeason.should_be_producing ? 'text-warning' : 'text-line'" class="text-xs">
          {{ nextSeason.should_be_producing ? 'Ya deberías estar produciendo' : 'Todavía hay tiempo para preparar' }}
          · {{ nextSeason.product_count }} producto{{ nextSeason.product_count === 1 ? '' : 's' }} en el catálogo
        </p>
      </div>
      <span class="text-xs text-brand shrink-0">Ver catálogo</span>
    </RouterLink>

    <div v-if="loading" class="grid grid-cols-2 md:grid-cols-3 gap-4">
      <div v-for="i in 6" :key="i" class="h-28 bg-surface rounded-xl animate-pulse" />
    </div>

    <template v-else-if="data">
      <!-- Alerta de materiales agotados -->
      <RouterLink
        v-if="data.materials_out_of_stock.length > 0"
        to="/admin/materials"
        class="flex items-center gap-2 mb-4 px-4 py-3 rounded-lg border border-yellow-800 bg-yellow-900/40 text-yellow-300 text-sm hover:bg-yellow-900/60 transition-colors"
      >
        <IconExclamationTriangle class="w-4 h-4 shrink-0" />
        <span>
          {{ data.materials_out_of_stock.length === 1 ? 'Hay 1 material agotado' : `Hay ${data.materials_out_of_stock.length} materiales agotados` }}:
          {{ data.materials_out_of_stock.map(m => m.name).join(', ') }}
        </span>
      </RouterLink>

      <!-- Entregas en riesgo -->
      <section v-if="data.late_orders.length > 0" class="mb-4 bg-surface border border-danger/40 rounded-xl p-4" aria-labelledby="late-title">
        <h2 id="late-title" class="flex items-center gap-1 text-sm font-semibold text-fg mb-3">
          <IconExclamationTriangle class="w-4 h-4 text-danger" /> Entregas en riesgo ({{ data.late_orders.length }})
          <InfoTooltip text="Pedidos que aún no están listos y cuya fecha de entrega estimada ya pasó o llega en 2 días o menos. Avísale al cliente antes de que pregunte, o dale prioridad en la impresora." />
        </h2>
        <ul class="divide-y divide-line/10">
          <li v-for="o in data.late_orders" :key="o.order_id">
            <RouterLink :to="`/admin/orders/${o.order_id}`" class="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-2 text-sm hover:text-brand/80">
              <span class="text-fg">{{ o.customer_first_name }} — {{ o.order_title }}</span>
              <span class="text-xs" :class="o.days_left < 0 ? 'text-danger' : 'text-warning'">
                {{ ORDER_STATUS_LABELS[o.status] ?? o.status }} · {{ lateText(o.days_left) }}
              </span>
            </RouterLink>
          </li>
        </ul>
      </section>

      <!-- Saldos por cobrar -->
      <section v-if="data.balances_due.length > 0" class="mb-4 bg-surface border border-line/20 rounded-xl p-4" aria-labelledby="balances-title">
        <h2 id="balances-title" class="flex items-center gap-1 text-sm font-semibold text-fg mb-3">
          Saldos por cobrar ({{ data.balances_due.length }} · {{ formatMXN(balancesTotal) }})
          <InfoTooltip text="Pedidos listos o entregados que todavía deben parte del total (pagos confirmados contra la cotización aceptada)." />
        </h2>
        <ul class="divide-y divide-line/10">
          <li v-for="b in data.balances_due" :key="b.order_id" class="flex flex-wrap items-center gap-x-4 gap-y-2 py-2 text-sm">
            <RouterLink :to="`/admin/orders/${b.order_id}`" class="flex-1 min-w-48 hover:text-brand/80">
              <span class="text-fg">{{ b.customer_first_name }} — {{ b.order_title }}</span>
              <span class="block text-xs text-line/70">
                Debe {{ formatMXN(b.balance) }} de {{ formatMXN(b.total) }} · {{ ORDER_STATUS_LABELS[b.status] ?? b.status }}
              </span>
            </RouterLink>
            <button
              type="button"
              class="px-3 py-1.5 rounded-lg border border-line/30 text-fg text-xs hover:bg-surface-alt transition-colors"
              @click="remindBalance(b)"
            >
              Recordar pago por WhatsApp
            </button>
          </li>
        </ul>
      </section>

      <!-- Cotizaciones sin respuesta -->
      <section v-if="data.unanswered_quotes.length > 0" class="mb-4 bg-surface border border-line/20 rounded-xl p-4" aria-labelledby="unanswered-title">
        <h2 id="unanswered-title" class="text-sm font-semibold text-fg mb-3">
          Cotizaciones sin respuesta ({{ data.unanswered_quotes.length }})
        </h2>
        <ul class="divide-y divide-line/10">
          <li v-for="q in data.unanswered_quotes" :key="q.order_id" class="flex flex-wrap items-center gap-x-4 gap-y-2 py-2 text-sm">
            <RouterLink :to="`/admin/orders/${q.order_id}`" class="flex-1 min-w-48 hover:text-brand/80">
              <span class="text-fg">{{ q.customer_first_name }} — {{ q.order_title }}</span>
              <span class="block text-xs text-line/70">
                {{ formatMXN(q.total_price) }} · enviada hace {{ daysSince(q.created_at) }} días<template v-if="q.expires_at"> · vence {{ formatDay(q.expires_at) }}</template>
              </span>
            </RouterLink>
            <button
              type="button"
              class="px-3 py-1.5 rounded-lg border border-line/30 text-fg text-xs hover:bg-surface-alt transition-colors"
              @click="followUp(q)"
            >
              Dar seguimiento por WhatsApp
            </button>
          </li>
        </ul>
      </section>

      <!-- Cards de resumen -->
      <div class="grid grid-cols-2 md:grid-cols-3 gap-4">
        <template v-for="metric in metrics" :key="metric.label">
          <RouterLink
            v-if="metric.to"
            :to="metric.to"
            class="block bg-surface border border-line/20 rounded-xl p-5 hover:border-line/30 transition-colors"
          >
            <div class="flex items-center justify-between mb-3">
              <component :is="metric.icon" class="w-6 h-6 text-line/70" />
              <div :class="['w-2 h-2 rounded-full', metric.color]" />
            </div>
            <p class="text-2xl font-semibold text-fg">{{ metric.value }}</p>
            <p class="flex items-center gap-1 text-line text-sm mt-0.5">{{ metric.label }} <InfoTooltip v-if="metric.help" :text="metric.help" /></p>
          </RouterLink>
          <div v-else class="bg-surface border border-line/20 rounded-xl p-5">
            <div class="flex items-center justify-between mb-3">
              <component :is="metric.icon" class="w-6 h-6 text-line/70" />
              <div :class="['w-2 h-2 rounded-full', metric.color]" />
            </div>
            <p class="text-2xl font-semibold text-fg">{{ metric.value }}</p>
            <p class="flex items-center gap-1 text-line text-sm mt-0.5">{{ metric.label }} <InfoTooltip v-if="metric.help" :text="metric.help" /></p>
            <p v-if="metric.sub" class="text-xs mt-1" :class="metric.subColor ?? 'text-line/70'">{{ metric.sub }}</p>
          </div>
        </template>
      </div>

      <!-- Ingresos por mes (barras horizontales) -->
      <div v-if="data.revenue_by_month.length" class="mt-8 bg-surface border border-line/20 rounded-xl p-5">
        <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-4">Ingresos por mes <InfoTooltip text="Pagos confirmados de cada mes. La barra más larga es el mes con más ingresos." /></h2>
        <div class="space-y-3">
          <div v-for="item in data.revenue_by_month" :key="item.month" class="flex items-center gap-3">
            <span class="text-xs text-line w-16 shrink-0">{{ formatMonth(item.month) }}</span>
            <div class="flex-1 bg-line/10 rounded-full h-5 overflow-hidden">
              <div
                class="bg-brand h-full rounded-full transition-all duration-500"
                :style="{ width: barWidth(item.revenue) }"
              />
            </div>
            <span class="text-xs text-line w-24 text-right shrink-0">{{ formatMXN(item.revenue) }}</span>
          </div>
        </div>
      </div>

      <!-- Ganancia real por mes -->
      <div v-if="data.profit_by_month.length" class="mt-6 bg-surface border border-line/20 rounded-xl p-5">
        <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-4">Ganancia real por mes <InfoTooltip :text="`Pedidos entregados en cada mes (cobrado − IVA − costo) más ventas de existencia (precio − costo). Verde si la ganancia por hora de impresora llega a tu mínimo de ${formatMXN(minimums.profitPerHour)}/h.`" /></h2>
        <div class="space-y-2">
          <div v-for="item in data.profit_by_month" :key="item.month" class="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 text-sm">
            <span class="text-line w-16 shrink-0">{{ formatMonth(item.month) }}</span>
            <span class="text-line/70 text-xs">{{ item.orders }} pedido{{ item.orders === 1 ? '' : 's' }}<span v-if="item.stock_sales"> · {{ item.stock_sales }} venta{{ item.stock_sales === 1 ? '' : 's' }} de existencia</span> · {{ Number(item.print_hours) }} h</span>
            <span class="ml-auto flex flex-col sm:flex-row sm:items-baseline sm:gap-6 text-right">
              <span class="font-medium text-fg">{{ formatMXN(item.profit) }}</span>
              <span :class="['text-xs sm:w-24', item.profit_per_hour !== null && Number(item.profit_per_hour) >= minimums.profitPerHour ? 'text-success' : 'text-danger']">
                {{ item.profit_per_hour !== null ? `${formatMXN(item.profit_per_hour)}/h` : '—' }}
              </span>
            </span>
          </div>
        </div>
      </div>

      <!-- Estadisticas y desglose -->
      <div class="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
        <!-- Tiempo promedio de entrega -->
        <div class="bg-surface border border-line/20 rounded-xl p-5">
          <p class="flex items-center gap-1 text-xs text-line uppercase tracking-wide mb-2">Tiempo promedio de entrega <InfoTooltip text="Cuántos días pasan en promedio desde que se crea un pedido hasta que lo entregas." /></p>
          <p class="text-3xl font-semibold text-fg">
            {{ data.avg_delivery_days !== null ? `${data.avg_delivery_days} d` : '—' }}
          </p>
          <p class="text-xs text-line/70 mt-1">Pedidos entregados este mes</p>
        </div>

        <!-- Tipos de solicitud -->
        <div class="bg-surface border border-line/20 rounded-xl p-5">
          <p class="flex items-center gap-1 text-xs text-line uppercase tracking-wide mb-3">Tipos de solicitud <InfoTooltip text="Cuántos pedidos llegaron por referencia (fotos), con archivo 3D del cliente o por enlace web." /></p>
          <div v-if="data.request_type_counts.length" class="space-y-2">
            <div v-for="rt in data.request_type_counts" :key="rt.request_type" class="flex justify-between">
              <span class="text-sm text-line">{{ REQUEST_TYPE_LABELS[rt.request_type] ?? rt.request_type }}</span>
              <span class="text-sm font-medium text-fg">{{ rt.count }}</span>
            </div>
          </div>
          <p v-else class="text-sm text-line/70">Sin pedidos este mes</p>
        </div>

        <!-- Pedidos por prioridad -->
        <div class="bg-surface border border-line/20 rounded-xl p-5">
          <p class="flex items-center gap-1 text-xs text-line uppercase tracking-wide mb-3">Por prioridad <InfoTooltip text="Cuántos pedidos son Normal, Urgente o Express." /></p>
          <div v-if="data.priority_counts.length" class="flex gap-3">
            <div
              v-for="pc in data.priority_counts"
              :key="pc.priority"
              :class="priorityBadgeClass(pc.priority)"
              class="flex-1 text-center rounded-lg py-2 px-1"
            >
              <p class="text-xl font-semibold">{{ pc.count }}</p>
              <p class="text-xs mt-0.5">{{ PRIORITY_LABELS[pc.priority] ?? pc.priority }}</p>
            </div>
          </div>
          <p v-else class="text-sm text-line/70">Sin pedidos este mes</p>
        </div>
      </div>
    </template>

    <AppAlert :message="errorMessage" class="mt-4" />
  </div>
</template>

<script setup lang="ts">
import { minimums } from '@/utils/pricingRules'
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { ref, onMounted, computed } from 'vue'
import { RouterLink } from 'vue-router'
import api from '@/services/api'
import AppAlert from '@/components/ui/AppAlert.vue'
import { IconClipboardList, IconChatBubble, IconPrinter, IconCheckCircle, IconCreditCard, IconCurrencyDollar, IconPackage, IconXCircle, IconExclamationTriangle } from '@/components/ui/icons'
import { getDashboard } from '../services/adminService'
import { openWhatsAppWeb } from '@/utils/whatsapp'
import { formatMXN, REQUEST_TYPE_LABELS, PRIORITY_LABELS, ORDER_STATUS_LABELS } from '@/utils/formatters'
import type { DashboardMetrics } from '@/types'

function lateText(days: number): string {
  if (days < 0) return `atrasado ${-days} ${-days === 1 ? 'día' : 'días'}`
  if (days === 0) return 'se entrega hoy'
  return `se entrega en ${days} ${days === 1 ? 'día' : 'días'}`
}

type BalanceDue = DashboardMetrics['balances_due'][number]

const balancesTotal = computed(() => (data.value?.balances_due ?? []).reduce((sum, b) => sum + Number(b.balance), 0))

function remindBalance(b: BalanceDue): void {
  const ready = b.status === 'DELIVERED' ? 'que ya te entregué' : 'que ya está listo'
  openWhatsAppWeb(
    b.customer_phone,
    `Hola ${b.customer_first_name}, te escribo por el pedido "${b.order_title}" ${ready}: ` +
      `queda un saldo de ${formatMXN(b.balance)}. Cuando puedas me mandas tu comprobante. ¡Gracias!`,
  )
}

type UnansweredQuote = DashboardMetrics['unanswered_quotes'][number]

function daysSince(iso: string): number {
  return Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000)
}

function formatDay(iso: string): string {
  return new Date(iso).toLocaleDateString('es-MX', { day: 'numeric', month: 'short' })
}

function followUp(q: UnansweredQuote): void {
  const message =
    `Hola ${q.customer_first_name}, ¿pudiste revisar la cotización de "${q.order_title}" ` +
    `por ${formatMXN(q.total_price)}? Si tienes dudas o quieres ajustar algo, con gusto te ayudo.` +
    (q.expires_at ? ` El precio se mantiene hasta el ${formatDay(q.expires_at)}.` : '')
  openWhatsAppWeb(q.customer_phone, message)
}

const data = ref<DashboardMetrics | null>(null)
const loading = ref(true)
const errorMessage = ref('')

const metrics = computed(() => {
  if (!data.value) return []
  const d = data.value

  const ordersDelta = d.orders_prev_month > 0
    ? Math.round((d.orders_this_month - d.orders_prev_month) / d.orders_prev_month * 100)
    : null

  return [
    { help: 'Pedidos recibidos que todavía no cotizas. Toca la tarjeta para verlos.', label: 'Pedidos pendientes', value: d.pending_orders, icon: IconClipboardList, color: 'bg-yellow-400', to: '/admin/orders?status=RECEIVED' },
    { help: 'Pedidos con cotización enviada que esperan respuesta del cliente.', label: 'Cotizados', value: d.quoted_orders, icon: IconChatBubble, color: 'bg-slate-400', to: '/admin/orders?status=QUOTED' },
    { help: 'Pedidos que se están imprimiendo ahora.', label: 'En impresión', value: d.printing_orders, icon: IconPrinter, color: 'bg-purple-400', to: '/admin/orders?status=PRINTING' },
    { help: 'Pedidos terminados que falta entregar o enviar.', label: 'Listos para entrega', value: d.ready_orders, icon: IconCheckCircle, color: 'bg-teal-400', to: '/admin/orders?status=READY' },
    { help: 'Pagos registrados que falta confirmar (revisa el comprobante en Pagos).', label: 'Pagos pendientes', value: d.pending_payments, icon: IconCreditCard, color: 'bg-pink-400', to: '/admin/payments' },
    { help: 'Pagos confirmados de pedidos este mes, más las ventas de piezas en existencia del catálogo. No cuenta pedidos eliminados.', label: 'Ingresos del mes', value: formatMXN(d.monthly_revenue), icon: IconCurrencyDollar, color: 'bg-green-400', to: null },
    {
      help: `Pedidos entregados este mes: lo cobrado menos IVA y menos el costo (material, luz, mano de obra, acabado, empaque, riesgo, desgaste de la impresora y envío). Ya descuenta los descuentos. También suma las ventas de piezas en existencia (precio − costo). Abajo, la ganancia entre horas de impresión contra tu mínimo de ${formatMXN(minimums.profitPerHour)}/h.`,
      label: 'Ganancia real del mes',
      value: formatMXN(d.monthly_profit),
      icon: IconCurrencyDollar,
      color: 'bg-emerald-400',
      to: null,
      sub: d.monthly_profit_per_hour !== null ? `${formatMXN(d.monthly_profit_per_hour)} por hora de impresora` : 'Sin pedidos entregados este mes',
      subColor: d.monthly_profit_per_hour !== null ? (Number(d.monthly_profit_per_hour) >= minimums.profitPerHour ? 'text-success' : 'text-danger') : undefined,
    },
    {
      help: 'Pedidos creados este mes, comparados con el mes anterior.',
      label: 'Pedidos del mes',
      value: d.orders_this_month,
      icon: IconPackage,
      color: 'bg-brand',
      to: null,
      sub: ordersDelta !== null ? `${ordersDelta > 0 ? '+' : ''}${ordersDelta}% vs mes anterior` : null,
      subColor: ordersDelta !== null ? (ordersDelta >= 0 ? 'text-success' : 'text-danger') : undefined,
    },
    {
      help: 'De los pedidos del mes, qué porcentaje se canceló. Arriba de 20% se marca en rojo.',
      label: 'Tasa de cancelación',
      value: `${d.cancellation_rate}%`,
      icon: IconXCircle,
      color: d.cancellation_rate > 20 ? 'bg-red-500' : 'bg-line',
      to: null,
    },
  ]
})

const maxRevenue = computed(() => {
  if (!data.value?.revenue_by_month.length) return 1
  return Math.max(...data.value.revenue_by_month.map(r => parseFloat(r.revenue)), 1)
})

function barWidth(revenue: string): string {
  const pct = (parseFloat(revenue) / maxRevenue.value) * 100
  return `${Math.max(pct, 2)}%`
}

function formatMonth(yyyymm: string): string {
  const [y, m] = yyyymm.split('-')
  const names = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
  return `${names[parseInt(m) - 1]} ${y.slice(2)}`
}

function priorityBadgeClass(priority: string): string {
  const map: Record<string, string> = {
    NORMAL: 'bg-line/10 text-fg',
    URGENT: 'bg-amber-900/40 text-amber-300',
    EXPRESS: 'bg-red-900/40 text-red-300',
  }
  return map[priority] ?? 'bg-line/10 text-fg'
}

const nextSeason = ref<{ label: string; days_left: number; should_be_producing: boolean; product_count: number } | null>(null)

onMounted(async () => {
  // Aviso secundario: si falla, el dashboard carga igual.
  api.get('/admin/catalog/upcoming/')
    .then(({ data: res }) => { nextSeason.value = res.data.results[0] ?? null })
    .catch(() => {})
  try {
    data.value = await getDashboard()
  } catch {
    errorMessage.value = 'Error al cargar el dashboard'
  } finally {
    loading.value = false
  }
})
</script>

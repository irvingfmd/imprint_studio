<template>
  <span :class="['inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium', colorClass]">
    {{ label }}
  </span>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { ORDER_STATUS_LABELS, PAYMENT_STATUS_LABELS, QUOTE_STATUS_LABELS } from '@/utils/formatters'
import type { OrderStatus, PaymentStatus } from '@/types'

const props = defineProps<{
  status: OrderStatus | PaymentStatus | string
  type?: 'order' | 'payment' | 'quote'
}>()

const label = computed(() => {
  if (props.type === 'payment') return PAYMENT_STATUS_LABELS[props.status] ?? props.status
  if (props.type === 'quote') return QUOTE_STATUS_LABELS[props.status] ?? props.status
  return ORDER_STATUS_LABELS[props.status] ?? props.status
})

/*
 * Colores de estado — semánticos, independientes de la paleta de marca
 * (ver .claude/commands/visual-identity.md). "amber" sustituye los estados
 * que antes usaban "orange" para no competir visualmente con el acento de
 * marca (#FF5E00, muy cercano al orange-* de Tailwind). "slate" sustituye
 * el único estado que usaba azul.
 */
const QUOTE_COLORS: Record<string, string> = {
  PENDING: 'bg-yellow-900/40 text-yellow-300 border border-yellow-800',
  ACCEPTED: 'bg-green-900/40 text-green-300 border border-green-800',
  REJECTED: 'bg-red-900/40 text-red-300 border border-red-800',
  EXPIRED: 'bg-line/10 text-line border border-line/20',
}

const PAYMENT_COLORS: Record<string, string> = {
  PENDING: 'bg-yellow-900/40 text-yellow-300 border border-yellow-800',
  CONFIRMED: 'bg-green-900/40 text-green-300 border border-green-800',
  REJECTED: 'bg-red-900/40 text-red-300 border border-red-800',
  NO_PAYMENT: 'bg-line/10 text-line border border-line/20',
  DEPOSIT_PENDING: 'bg-amber-900/40 text-amber-300 border border-amber-800',
  DEPOSIT_PAID: 'bg-lime-900/40 text-lime-300 border border-lime-800',
  BALANCE_PENDING: 'bg-amber-900/40 text-amber-300 border border-amber-800',
  FULLY_PAID: 'bg-green-900/40 text-green-300 border border-green-800',
  REFUNDED: 'bg-purple-900/40 text-purple-300 border border-purple-800',
}

const ORDER_COLORS: Record<string, string> = {
  RECEIVED: 'bg-line/10 text-line border border-line/20',
  PENDING_ANALYSIS: 'bg-slate-800/60 text-slate-300 border border-slate-700',
  QUOTED: 'bg-yellow-900/40 text-yellow-300 border border-yellow-800',
  APPROVED: 'bg-cyan-900/40 text-cyan-300 border border-cyan-800',
  PENDING_DEPOSIT: 'bg-amber-900/40 text-amber-300 border border-amber-800',
  DEPOSIT_PAID: 'bg-lime-900/40 text-lime-300 border border-lime-800',
  PRINTING: 'bg-purple-900/40 text-purple-300 border border-purple-800',
  POST_PROCESSING: 'bg-indigo-900/40 text-indigo-300 border border-indigo-800',
  READY: 'bg-teal-900/40 text-teal-300 border border-teal-800',
  PENDING_BALANCE: 'bg-amber-900/40 text-amber-300 border border-amber-800',
  FULLY_PAID: 'bg-green-900/40 text-green-300 border border-green-800',
  DELIVERED: 'bg-emerald-900/40 text-emerald-300 border border-emerald-800',
  CANCELLED: 'bg-red-900/40 text-red-300 border border-red-800',
}

const colorClass = computed(() => {
  const map = props.type === 'payment' ? PAYMENT_COLORS
    : props.type === 'quote' ? QUOTE_COLORS
    : ORDER_COLORS
  const color = map[props.status]
  if (!color && import.meta.env.DEV) {
    console.warn(`[StatusBadge] Status desconocido: "${props.status}" (type: ${props.type ?? 'order'})`)
  }
  return color ?? 'bg-line/10 text-line border border-line/20'
})
</script>

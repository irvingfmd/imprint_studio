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
  PENDING: 'bg-yellow-100 text-yellow-700 border border-yellow-300',
  ACCEPTED: 'bg-green-100 text-green-700 border border-green-300',
  REJECTED: 'bg-red-100 text-red-700 border border-red-300',
  EXPIRED: 'bg-line/10 text-line border border-line/20',
}

const PAYMENT_COLORS: Record<string, string> = {
  PENDING: 'bg-yellow-100 text-yellow-700 border border-yellow-300',
  CONFIRMED: 'bg-green-100 text-green-700 border border-green-300',
  REJECTED: 'bg-red-100 text-red-700 border border-red-300',
  NO_PAYMENT: 'bg-line/10 text-line border border-line/20',
  DEPOSIT_PENDING: 'bg-amber-100 text-amber-700 border border-amber-300',
  DEPOSIT_PAID: 'bg-lime-100 text-lime-700 border border-lime-300',
  BALANCE_PENDING: 'bg-amber-100 text-amber-700 border border-amber-300',
  FULLY_PAID: 'bg-green-100 text-green-700 border border-green-300',
  REFUNDED: 'bg-purple-100 text-purple-700 border border-purple-300',
}

const ORDER_COLORS: Record<string, string> = {
  RECEIVED: 'bg-line/10 text-line border border-line/20',
  PENDING_ANALYSIS: 'bg-slate-100 text-slate-700 border border-slate-300',
  QUOTED: 'bg-yellow-100 text-yellow-700 border border-yellow-300',
  APPROVED: 'bg-cyan-100 text-cyan-700 border border-cyan-300',
  PENDING_DEPOSIT: 'bg-amber-100 text-amber-700 border border-amber-300',
  DEPOSIT_PAID: 'bg-lime-100 text-lime-700 border border-lime-300',
  PRINTING: 'bg-purple-100 text-purple-700 border border-purple-300',
  POST_PROCESSING: 'bg-indigo-100 text-indigo-700 border border-indigo-300',
  READY: 'bg-teal-100 text-teal-700 border border-teal-300',
  PENDING_BALANCE: 'bg-amber-100 text-amber-700 border border-amber-300',
  FULLY_PAID: 'bg-green-100 text-green-700 border border-green-300',
  DELIVERED: 'bg-emerald-100 text-emerald-700 border border-emerald-300',
  CANCELLED: 'bg-red-100 text-red-700 border border-red-300',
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

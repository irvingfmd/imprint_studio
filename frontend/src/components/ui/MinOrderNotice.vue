<template>
  <p v-if="Number(total) < MIN_ORDER" class="text-xs mt-0.5 inline-flex items-center gap-1 text-warning">
    Encargo abajo del pedido mínimo de {{ formatMXN(MIN_ORDER) }}
    <InfoTooltip
      :text="`Tu regla (docs/business/07-market-ceiling.md) pide al menos ${formatMXN(MIN_ORDER)} por encargo: cubre atender, laminar, preparar la impresora y entregar. Ofrece completar con otra pieza (llavero, figura) o cobra ${formatMXN(MIN_ORDER)}. No aplica a piezas ya impresas; a clientes frecuentes lo puedes perdonar.`"
    />
  </p>
</template>

<script setup lang="ts">
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { formatMXN } from '@/utils/formatters'

// Pedido mínimo de la regla de techo de mercado (decisión del dueño, 2026-12-21).
// ponytail: solo avisa, no bloquea; las excepciones las decide el dueño.
const MIN_ORDER = 100

defineProps<{ total: string | number }>()
</script>

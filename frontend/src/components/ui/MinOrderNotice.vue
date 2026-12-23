<template>
  <p v-if="Number(total) < minimums.order" class="text-xs mt-0.5 inline-flex items-center gap-1 text-warning">
    Encargo abajo del pedido mínimo de {{ formatMXN(minimums.order) }}
    <InfoTooltip
      :text="`Tu regla (docs/business/07-market-ceiling.md) pide al menos ${formatMXN(minimums.order)} por encargo: cubre atender, laminar, preparar la impresora y entregar. Ofrece completar con otra pieza (llavero, figura) o cobra ${formatMXN(minimums.order)}. No aplica a piezas ya impresas; a clientes frecuentes lo puedes perdonar.`"
    />
  </p>
</template>

<script setup lang="ts">
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { formatMXN } from '@/utils/formatters'

import { minimums } from '@/utils/pricingRules'

// ponytail: solo avisa, no bloquea; las excepciones las decide el dueño.

defineProps<{ total: string | number }>()
</script>

// Segmentos de la gráfica "Distribución del precio" a partir de un cálculo de cotización.
// Colores: paleta de marca (coral, lima, crema, lavanda) más tonos derivados para que
// cada parte se distinga sobre el fondo oscuro.
import type { QuoteCalculation } from '@/types'
import type { CostSegment } from '@/components/ui/CostDonut.vue'

export function quoteCostSegments(q: QuoteCalculation): CostSegment[] {
  return [
    { label: 'Material', value: Number(q.material_cost), color: '#FF6F61' },
    { label: 'Energía', value: Number(q.energy_cost), color: '#D4F34A' },
    { label: 'Mano de obra', value: Number(q.labor_cost), color: '#5B7CFF' },
    { label: 'Post-procesado', value: Number(q.post_processing_cost), color: '#FFB4A8' },
    { label: 'Empaque', value: Number(q.packaging_cost), color: '#C9C6D9' },
    { label: 'Riesgo', value: Number(q.risk_cost), color: '#F5C26B' },
    { label: 'Depreciación', value: Number(q.depreciation_cost), color: '#8B87F5' },
    { label: 'Envío', value: Number(q.shipping_cost), color: '#7DD3FC' },
    { label: 'Ganancia', value: Number(q.profit_amount), color: '#4ADE80' },
    { label: 'IVA', value: Number(q.tax_amount), color: '#F6F0E4' },
  ]
}

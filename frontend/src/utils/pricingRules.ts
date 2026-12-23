// Mínimos de la regla de techo de mercado (docs/business/07-market-ceiling.md, decisión del dueño 2026-12-21).
// ponytail: constantes aquí; pasarlas a Configuración si se vuelven a cambiar seguido.
import { reactive } from 'vue'

// Mínimos de rentabilidad; se editan en Configuración y se cargan al abrir la app
// (AppLayout → loadMinimums). Mientras cargan, valen lo que dice la regla del negocio.
export const minimums = reactive({ profitPerHour: 30, order: 100 })

export function setMinimums(cfg: { min_profit_per_hour: string; min_order_amount: string }): void {
  minimums.profitPerHour = Number(cfg.min_profit_per_hour)
  minimums.order = Number(cfg.min_order_amount)
}

// Horas de impresión por día hábil; mismo valor que PRINT_HOURS_PER_DAY en
// backend/apps/production/services.py (justificado con el Print History de Bambu Studio).
export const PRINT_HOURS_PER_DAY = 12

/**
 * Reparte las placas en días de hasta PRINT_HOURS_PER_DAY horas, en el orden en que se imprimen.
 * Una placa no se parte: si no cabe en lo que queda del día, pasa al siguiente.
 * ponytail: orden secuencial, no acomodo óptimo; basta para saber cuántos días y qué va cada día.
 */
export function planPlatesByDay<T extends { hours: number }>(plates: T[]): { plates: T[]; hours: number }[] {
  const days: { plates: T[]; hours: number }[] = []
  for (const plate of plates) {
    const day = days[days.length - 1]
    if (day && day.hours + plate.hours <= PRINT_HOURS_PER_DAY) {
      day.plates.push(plate)
      day.hours += plate.hours
    } else {
      days.push({ plates: [plate], hours: plate.hours })
    }
  }
  return days
}

// Techo estimado por categoría, extremo bajo (origen D, 07-market-ceiling.md sección 4).
// Piezas funcionales no tienen estimado: siempre se busca el techo.
export const CATEGORY_CEILINGS = [
  { key: 'series', label: 'Piezas pequeñas en serie (fichas, llaveros simples)', low: 2 },
  { key: 'small', label: 'Llaveros / figuras chicas (≤ 5 cm)', low: 30 },
  { key: 'medium', label: 'Figuras medianas (5–15 cm)', low: 80 },
  { key: 'large', label: 'Figuras grandes (> 15 cm)', low: 250 },
] as const
export const SEASON_CEILING_BONUS = 0.2 // +20–30 % en temporada: extremo bajo
export const CUSTOM_CEILING_BONUS = 0.3 // +30–50 % personalizado: extremo bajo

/**
 * Caso de decisión (sección 6), todo comparado con IVA como lo ve el cliente:
 * 1 = costo × 3 cabe bajo el techo · 2 = no cabe, pero el costo es ≤ la mitad del techo · 3 = no es rentable.
 * marginToCeiling = margen con el que el total llega justo al techo (null si quedaría abajo del costo).
 */
export function evaluateCeiling(cost: number, taxRate: number, ceilingTotal: number) {
  const withTax = (x: number) => x * (1 + taxRate)
  const decisionCase = withTax(cost * 3) <= ceilingTotal ? 1 : withTax(cost) <= ceilingTotal / 2 ? 2 : 3
  const raw = cost > 0 ? (ceilingTotal / (1 + taxRate) / cost - 1) * 100 : -1
  const marginToCeiling = raw >= 0 ? Math.floor(raw * 100) / 100 : null
  return { decisionCase, cost3: withTax(cost * 3), marginToCeiling }
}

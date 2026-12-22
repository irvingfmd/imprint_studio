// Mínimos de la regla de techo de mercado (docs/business/07-market-ceiling.md, decisión del dueño 2026-12-21).
// ponytail: constantes aquí; pasarlas a Configuración si se vuelven a cambiar seguido.
export const MIN_PROFIT_PER_HOUR = 30
export const MIN_ORDER = 100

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

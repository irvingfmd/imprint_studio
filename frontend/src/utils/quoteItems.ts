import type { QuoteItem } from '@/types'
import type { PieceDraft } from '@/components/ui/QuotePiecesEditor.vue'

/** Piezas capturadas en el formulario → lo que espera el backend (sin renglones vacíos). */
export function piecesToItems(pieces: PieceDraft[]): QuoteItem[] {
  return pieces
    .filter((p) => p.name.trim())
    .map((p) => ({
      name: p.name.trim(),
      quantity: Math.max(1, Math.round(Number(p.quantity) || 1)),
      grams: p.grams !== '' && Number(p.grams) > 0 ? String(Number(p.grams)) : null,
    }))
}

/** Horas decimales → días / horas / minutos para los tres campos del formulario. */
export function hoursToDhm(hours: number): { days: string; hrs: string; mins: string } {
  const totalMinutes = Math.round(hours * 60)
  const days = Math.floor(totalMinutes / 1440)
  const hrs = Math.floor((totalMinutes % 1440) / 60)
  const mins = totalMinutes % 60
  return { days: days ? String(days) : '', hrs: hrs ? String(hrs) : '', mins: mins ? String(mins) : '' }
}

// Utilidades de formato para la UI

export function formatMXN(amount: string | number): string {
  const num = typeof amount === 'string' ? parseFloat(amount) : amount
  return new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' }).format(num)
}

// Regla de nombres de archivo del negocio (2026-11-20): AAAA-MM-DD_Cliente_Proyecto_COT.pdf
// Sin espacios, acentos ni "ñ". Cliente pegado en mayúscula inicial (SoanaReyes); proyecto
// con guiones (Pokemon-Lote1). Los .3mf/.gcode del mismo trabajo usan el mismo nombre base.
function plainWords(text: string): string[] {
  return text
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '') // acentos y la tilde de la ñ
    .replace(/[^A-Za-z0-9]+/g, ' ')
    .trim()
    .split(' ')
    .filter(Boolean)
    .map((w) => w[0]!.toUpperCase() + w.slice(1))
}

/** Fecha local de México como AAAA-MM-DD (hoy si no se pasa). */
export function isoDay(date?: string | Date): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Mexico_City' }).format(date ? new Date(date) : new Date())
}

/** "2026-11-20_SoanaReyes_Bandeja": nombre base para el PDF y los archivos de impresión. */
export function fileBaseName(date: string | Date | undefined, client: string, project: string): string {
  const parts = [isoDay(date), plainWords(client).join(''), plainWords(project).join('-')]
  return parts.filter(Boolean).join('_')
}

/** "2026-11-20_SoanaReyes_Bandeja_COT_V2.pdf"; la copia interna agrega _INTERNA. */
export function quotePdfFilename(
  base: string,
  options: { version?: number; internal?: boolean; kind?: 'COT' | 'EST' } = {},
): string {
  const { version = 1, internal = false, kind = 'COT' } = options
  return `${base}_${kind}${version > 1 ? `_V${version}` : ''}${internal ? '_INTERNA' : ''}.pdf`
}

export function formatDate(iso: string): string {
  // Fechas "solo fecha" (YYYY-MM-DD, ej. Holiday.holiday_date — un
  // DateField de Django, sin hora) las interpreta JS como medianoche UTC;
  // convertirlas a hora de México (UTC-6) las recorre un día hacia atrás
  // (ej. "2026-01-01" se mostraba como "31 dic 2025"). Para esas se
  // formatea en UTC, sin reinterpretar. Para timestamps reales (con hora,
  // ej. expires_at/delivered_at) sí se quiere la conversión a México —
  // ahí la fecha calendario correcta depende de a qué hora local cae.
  const isDateOnly = /^\d{4}-\d{2}-\d{2}$/.test(iso)
  return new Intl.DateTimeFormat('es-MX', {
    day: '2-digit', month: 'short', year: 'numeric',
    timeZone: isDateOnly ? 'UTC' : 'America/Mexico_City',
  }).format(new Date(iso))
}

// El backend serializa los DecimalField con sus decimales fijos ("330.00", "10.00").
// Para campos editables no queremos forzar esos ceros — el usuario decide cuándo
// usar decimales. Quita los ceros de más sin tocar la precisión real del valor.
export function trimDecimal(value: string | number): string {
  const num = typeof value === 'string' ? parseFloat(value) : value
  return Number.isFinite(num) ? String(num) : String(value)
}

// Algunas notas del historial de estados (ej. "Cotización #ABC123 generada.
// Total: $232.40") traen el monto pegado al texto en una sola oración plana.
// Se separa para poder darle su propio tratamiento tipográfico (monto en
// blanco/negrita) en vez de perderse como texto gris corrido.
export function parseHistoryNote(notes: string): { text: string; amount: string | null } {
  const match = notes.match(/^(.*?)\s*Total:\s*\$([\d.]+)\s*$/)
  if (!match) return { text: notes, amount: null }
  return { text: match[1].trim(), amount: match[2] }
}

export function formatDateTime(iso: string): string {
  return new Intl.DateTimeFormat('es-MX', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
    timeZone: 'America/Mexico_City',
  }).format(new Date(iso))
}

// Etiquetas en español para los estados del pedido
export const ORDER_STATUS_LABELS: Record<string, string> = {
  RECEIVED: 'Recibido',
  PENDING_ANALYSIS: 'Pendiente de análisis',
  QUOTED: 'Cotizado',
  APPROVED: 'Aprobado',
  PENDING_DEPOSIT: 'Pendiente de anticipo',
  DEPOSIT_PAID: 'Anticipo pagado',
  PRINTING: 'En impresión',
  POST_PROCESSING: 'En postprocesado',
  READY: 'Listo',
  PENDING_BALANCE: 'Pendiente de saldo',
  FULLY_PAID: 'Pagado completo',
  DELIVERED: 'Entregado',
  CANCELLED: 'Cancelado',
}

export const PRIORITY_LABELS: Record<string, string> = {
  NORMAL: 'Normal',
  URGENT: 'Urgente',
  EXPRESS: 'Express',
}

export const PAYMENT_STATUS_LABELS: Record<string, string> = {
  // Estados de transacción de pago (Payment.payment_status)
  PENDING: 'Pendiente',
  CONFIRMED: 'Confirmado',
  REJECTED: 'Rechazado',
  // Estados de pago del pedido (Order.payment_status)
  NO_PAYMENT: 'Sin pago',
  DEPOSIT_PENDING: 'Anticipo pendiente',
  DEPOSIT_PAID: 'Anticipo pagado',
  BALANCE_PENDING: 'Saldo pendiente',
  FULLY_PAID: 'Pagado completo',
  REFUNDED: 'Reembolsado',
}

export const PAYMENT_TYPE_LABELS: Record<string, string> = {
  DEPOSIT: 'Anticipo',
  BALANCE: 'Saldo',
  FULL_PAYMENT: 'Pago completo',
  REFUND: 'Reembolso',
}

export const QUOTE_STATUS_LABELS: Record<string, string> = {
  PENDING: 'Pendiente',
  ACCEPTED: 'Aceptada',
  REJECTED: 'Rechazada',
  EXPIRED: 'Vencida',
}

export const REQUEST_TYPE_LABELS: Record<string, string> = {
  REFERENCE: 'Por referencia',
  PRINTABLE_FILE: 'Archivo 3D',
  WEB_MODEL: 'Enlace web',
}

export const DELIVERY_METHOD_LABELS: Record<string, string> = {
  PICKUP: 'Recolección personal',
  SHIPPING: 'Envío a domicilio',
}

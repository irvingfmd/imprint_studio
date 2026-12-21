// Extrae un mensaje de error legible de una respuesta de axios/DRF.
//
// El backend responde 400 con { message: "Validation error", errors: {...} }
// — el "message" es siempre el mismo texto genérico en inglés por diseño
// (ver core/exceptions/handler.py), el detalle real de qué falló y por qué
// vive en "errors" (por campo, a veces anidado). Además hay fallos que ni
// siquiera llegan con JSON (servidor apagado, ruta inexistente, error 500):
// cada caso dice qué pasó y qué hacer, en vez de un "Error al guardar" mudo.

// Nombres de campo del backend → etiqueta que ve el usuario.
const FIELD_LABELS: Record<string, string> = {
  name: 'Nombre',
  brand: 'Marca',
  material_type: 'Tipo de material',
  price_per_kg: 'Precio por kg',
  available_colors: 'Colores',
  in_stock: 'Disponible',
  is_active: 'Activo',
  first_name: 'Nombre',
  last_name: 'Apellido',
  phone: 'Teléfono',
  email: 'Correo',
  role: 'Rol',
  code: 'Código',
  description: 'Descripción',
  discount_type: 'Tipo de descuento',
  value: 'Valor',
  max_uses: 'Usos máximos',
  min_order_amount: 'Monto mínimo',
  valid_from: 'Vigente desde',
  valid_until: 'Vigente hasta',
  purchase_cost: 'Costo de compra',
  estimated_lifetime_hours: 'Vida útil estimada',
  power_watts: 'Potencia (W)',
  amount: 'Monto',
  notes: 'Notas',
  reason: 'Motivo',
}

// Aplana los errores anidados de DRF ({campo: ["msg"]}, {campo: [{sub: ["msg"]}]},
// {campo: {sub: ["msg"]}}) a una lista de "Campo: detalle".
function flattenErrors(value: unknown, path: string[] = []): string[] {
  if (value == null) return []
  if (typeof value === 'string') {
    const field = path[0]
    const label = field && field !== 'non_field_errors' ? (FIELD_LABELS[field] ?? field) : ''
    return [label ? `${label}: ${value}` : value]
  }
  if (Array.isArray(value)) {
    return value.flatMap((v, i) => flattenErrors(v, [...path, String(i)]))
  }
  if (typeof value === 'object') {
    return Object.entries(value as Record<string, unknown>).flatMap(([k, v]) =>
      flattenErrors(v, [...path, k]),
    )
  }
  return [String(value)]
}

export function extractErrorMessage(err: any, fallback = 'Error al guardar'): string {
  const response = err?.response

  // Sin respuesta: el navegador no llegó al servidor.
  if (!response) {
    return `${fallback}: no se pudo conectar con el servidor. Verifica que el backend esté encendido y vuelve a intentar.`
  }

  const { status, data } = response
  const isJson = data && typeof data === 'object'

  if (isJson && data.errors && typeof data.errors === 'object') {
    const lines = [...new Set(flattenErrors(data.errors))]
    if (lines.length) return lines.join(' · ')
  }

  // Mensajes de negocio específicos del backend (ValueError → error_response).
  const message = isJson && typeof data.message === 'string' ? data.message : ''
  const generic = ['Validation error', 'Resource not found', 'Permission denied', 'Authentication required']
  if (message && !generic.includes(message)) return message

  if (status === 400) return `${fallback}: el servidor rechazó los datos. Revisa los campos del formulario.`
  if (status === 401 || status === 403) return `${fallback}: el servidor no permitió la acción (${status}). Reinicia el backend y recarga la página.`
  if (status === 404) return `${fallback}: el servidor no encontró esa ruta (404). Puede haber un servidor viejo abierto en el puerto 8000; ciérralo, reinicia el backend y recarga.`
  if (status === 429) return `${fallback}: demasiados intentos seguidos. Espera unos minutos y vuelve a intentar.`
  if (status >= 500) return `${fallback}: error interno del servidor (${status}). Revisa la consola del backend para ver el detalle.`
  return `${fallback} (error ${status}).`
}

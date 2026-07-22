// Extrae un mensaje de error legible de una respuesta de axios/DRF.
//
// El backend responde 400 con { message: "Validation error", errors: {...} }
// — el "message" es siempre el mismo texto genérico en inglés por diseño
// (ver core/exceptions/handler.py), el detalle real de qué falló y por qué
// vive en "errors" (un dict por campo). Mostrar solo "message" deja al
// usuario sin ninguna pista de qué corregir.
export function extractErrorMessage(err: any, fallback = 'Error al guardar'): string {
  const data = err?.response?.data
  const errors = data?.errors
  if (errors && typeof errors === 'object' && !Array.isArray(errors)) {
    const [field, value] = Object.entries(errors)[0] ?? []
    if (field) {
      const detail = Array.isArray(value) ? value[0] : String(value)
      return `${field}: ${detail}`
    }
  }
  return data?.message ?? fallback
}

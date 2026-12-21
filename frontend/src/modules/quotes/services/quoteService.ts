// Acciones sobre una cotización que usa el panel admin (aceptar, rechazar, PDF)
import api from '@/services/api'

export async function acceptQuote(
  quoteId: string,
  paymentOption: 'DEPOSIT' | 'FULL_PAYMENT',
  discountCode?: string,
): Promise<void> {
  await api.put(`/quotes/${quoteId}/accept/`, {
    payment_option: paymentOption,
    discount_code: discountCode || undefined,
  })
}

export async function rejectQuote(quoteId: string, reason: string): Promise<void> {
  await api.put(`/quotes/${quoteId}/reject/`, { reason })
}

export async function downloadQuotePDF(
  quoteId: string,
  filename: string,
  copy?: 'client',
): Promise<void> {
  const response = await api.get(`/quotes/${quoteId}/pdf/`, {
    responseType: 'blob',
    params: copy ? { copy } : undefined,
  })
  const url = URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }))
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

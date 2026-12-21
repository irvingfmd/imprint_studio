// Servicios de pedidos reutilizados por el panel admin — ningún cliente
// inicia sesión en el sitio (decisión 2026-10-16), así que estas llamadas
// las hace el admin contra los endpoints de cliente (que ya permiten admin
// vía is_owner_or_admin), nunca el propio cliente.
import api from '@/services/api'
import type { OrderFile, ProductionHistoryEntry, PaginatedResponse } from '@/types'

export async function listOrderFiles(orderId: string): Promise<PaginatedResponse<OrderFile>> {
  const { data } = await api.get(`/orders/${orderId}/files/`)
  return data.data
}

export async function uploadOrderFile(orderId: string, file: File, fileType: string): Promise<void> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('file_type', fileType)
  await api.post(`/orders/${orderId}/files/`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export async function addWebModelLink(orderId: string, url: string, modelName: string): Promise<void> {
  await api.post(`/orders/${orderId}/files/`, {
    file_url: url,
    file_type: 'WEB_MODEL',
    original_filename: modelName,
  })
}

export async function listProductionHistory(orderId: string): Promise<PaginatedResponse<ProductionHistoryEntry>> {
  const { data } = await api.get(`/orders/${orderId}/production-history/`)
  return data.data
}

export async function getReview(orderId: string): Promise<{ id: string; rating: number; comment: string; created_at: string } | null> {
  const { data } = await api.get(`/orders/${orderId}/review/`)
  return data.data
}

export async function createReview(orderId: string, rating: number, comment: string): Promise<void> {
  await api.post(`/orders/${orderId}/review/`, { rating, comment })
}

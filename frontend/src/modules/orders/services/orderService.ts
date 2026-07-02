// Servicios de pedidos para clientes
import api from '@/services/api'
import type { Order, OrderFile, OrderSummary, OrderEvent, ProductionHistoryEntry, PaginatedResponse } from '@/types'

export async function listOrders(): Promise<PaginatedResponse<OrderSummary>> {
  const { data } = await api.get('/orders/')
  return data.data
}

export async function getOrder(orderId: string): Promise<Order> {
  const { data } = await api.get(`/orders/${orderId}/`)
  return data.data
}

export async function createOrder(payload: {
  request_type: string
  title: string
  description: string
  color: string
  quantity: number
  priority: string
  delivery_method: string
}): Promise<{ id: string }> {
  const { data } = await api.post('/orders/', payload)
  return data.data
}

export async function cancelOrder(orderId: string, reason: string): Promise<void> {
  await api.put(`/orders/${orderId}/cancel/`, { reason })
}

export async function assignShippingAddress(orderId: string, shippingAddressId: string): Promise<void> {
  await api.put(`/orders/${orderId}/shipping-address/`, { shipping_address_id: shippingAddressId })
}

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

export async function repeatOrder(orderId: string): Promise<{ id: string; status: string }> {
  const { data } = await api.post(`/orders/${orderId}/repeat/`)
  return data.data
}

export async function listProductionHistory(orderId: string): Promise<PaginatedResponse<ProductionHistoryEntry>> {
  const { data } = await api.get(`/orders/${orderId}/production-history/`)
  return data.data
}

export async function listOrderEvents(orderId: string): Promise<PaginatedResponse<OrderEvent>> {
  const { data } = await api.get(`/orders/${orderId}/events/`)
  return data.data
}

export async function getReview(orderId: string): Promise<{ id: string; rating: number; comment: string; created_at: string } | null> {
  const { data } = await api.get(`/orders/${orderId}/review/`)
  return data.data
}

export async function createReview(orderId: string, rating: number, comment: string): Promise<void> {
  await api.post(`/orders/${orderId}/review/create/`, { rating, comment })
}

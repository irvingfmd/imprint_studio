// Servicios de autenticación — sin inicio de sesión (uso local)
import api from '@/services/api'
import type { User } from '@/types'

export async function getMe(): Promise<User> {
  const { data } = await api.get('/auth/me/')
  return data.data
}

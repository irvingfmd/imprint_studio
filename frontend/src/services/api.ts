// Cliente HTTP centralizado con manejo automático de JWT
import axios from 'axios'
import type { AxiosInstance, InternalAxiosRequestConfig } from 'axios'

const api: AxiosInstance = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

// Agrega el token de acceso a cada request
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// El refresh token es de un solo uso (ROTATE_REFRESH_TOKENS +
// BLACKLIST_AFTER_ROTATION). Si varias peticiones expiran a la vez (ej. un
// Promise.all de varias llamadas), cada una NO debe disparar su propio
// refresh — la segunda llegaría con el token ya rotado/invalidado por la
// primera y forzaría un logout de una sesión en realidad válida. Se comparte
// una sola promesa de refresh entre peticiones concurrentes.
let refreshPromise: Promise<string> | null = null

function refreshAccessToken(refresh: string): Promise<string> {
  if (!refreshPromise) {
    refreshPromise = axios
      .post('/api/v1/auth/token/refresh/', { refresh })
      .then(({ data }) => {
        localStorage.setItem('access_token', data.access)
        return data.access as string
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

// Refresca el token automáticamente en respuestas 401
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true
      const refresh = localStorage.getItem('refresh_token')
      if (refresh) {
        try {
          const access = await refreshAccessToken(refresh)
          originalRequest.headers.Authorization = `Bearer ${access}`
          return api(originalRequest)
        } catch {
          try {
            await axios.post('/api/v1/auth/logout/', { refresh }, {
              headers: { Authorization: `Bearer ${localStorage.getItem('access_token')}` },
            })
          } catch {}
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
          window.location.href = '/login'
        }
      } else {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  },
)

export default api

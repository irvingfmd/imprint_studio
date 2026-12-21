// Cliente HTTP centralizado — sin inicio de sesión (uso local, el backend
// autentica toda petición como el admin con LOCAL_NO_LOGIN=True)
import axios from 'axios'
import type { AxiosInstance } from 'axios'

const api: AxiosInstance = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

export default api

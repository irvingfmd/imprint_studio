// Store del usuario actual (el admin con el que el backend autentica en uso local)
import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { User } from '@/types'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)

  function setUser(u: User) {
    user.value = u
  }

  return { user, setUser }
})

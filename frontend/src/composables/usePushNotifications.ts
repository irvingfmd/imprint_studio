// Notificaciones push (Web Push API) — suscribe/desuscribe el navegador
// actual. Sin VAPID_PUBLIC_KEY configurada en el backend, subscribe()
// lanza un error claro en vez de intentarlo a ciegas.
import { ref } from 'vue'
import api from '@/services/api'

const isSubscribed = ref(false)
const isSupported = 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window

function urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4)
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/')
  const rawData = window.atob(base64)
  return Uint8Array.from([...rawData].map(char => char.charCodeAt(0)))
}

export function usePushNotifications() {
  async function checkSubscription() {
    if (!isSupported) return
    try {
      const reg = await navigator.serviceWorker.ready
      const sub = await reg.pushManager.getSubscription()
      isSubscribed.value = !!sub
    } catch {
      isSubscribed.value = false
    }
  }

  async function subscribe() {
    if (!isSupported) {
      throw new Error('Tu navegador no soporta notificaciones push.')
    }

    const { data } = await api.get('/notifications/vapid-public-key/')
    if (!data.data.enabled) {
      throw new Error('Las notificaciones push no están configuradas todavía.')
    }

    const permission = await Notification.requestPermission()
    if (permission !== 'granted') {
      throw new Error('Permiso de notificaciones denegado.')
    }

    const reg = await navigator.serviceWorker.ready
    const subscription = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(data.data.public_key) as BufferSource,
    })
    const json = subscription.toJSON()
    await api.post('/notifications/push-subscriptions/', { endpoint: json.endpoint, keys: json.keys })
    isSubscribed.value = true
  }

  async function unsubscribe() {
    const reg = await navigator.serviceWorker.ready
    const subscription = await reg.pushManager.getSubscription()
    if (subscription) {
      await api.delete('/notifications/push-subscriptions/', { data: { endpoint: subscription.endpoint } })
      await subscription.unsubscribe()
    }
    isSubscribed.value = false
  }

  return { isSubscribed, isSupported, checkSubscription, subscribe, unsubscribe }
}

// Abre el chat del cliente en WhatsApp Web con el mensaje listo (sin API de WhatsApp:
// es solo un enlace). Acepta "+529612629602", "961 262 9602", etc.; a 10 dígitos le
// agrega la lada 52.
export function whatsappWebUrl(phone: string, message: string): string {
  let digits = phone.replace(/\D/g, '')
  if (digits.length === 10) digits = `52${digits}`
  return `https://web.whatsapp.com/send?phone=${digits}&text=${encodeURIComponent(message)}`
}

// Siempre la misma pestaña: si WhatsApp Web ya está abierto, cambia de chat ahí mismo en
// vez de abrir otra pestaña (WhatsApp Web solo funciona en una a la vez).
export function openWhatsAppWeb(phone: string, message: string): void {
  window.open(whatsappWebUrl(phone, message), 'tonko-whatsapp-web')
}

# API Specification

## Tonko

Versión: 3.0

Estado: Aprobado para implementación

---

# Propósito

Este documento define la especificación oficial de la API REST de Tonko.

La API será consumida por:

* Frontend Vue 3
* Aplicaciones móviles futuras
* Integraciones externas futuras
* Herramientas administrativas
* Automatizaciones
* Futuras integraciones de IA

Toda implementación deberá respetar este contrato.

---

# Estándares Generales

## Arquitectura

Estilo:

```text
REST API
```

---

## Formato de Datos

Todas las peticiones y respuestas utilizan:

```text
application/json
```

Excepto carga de archivos:

```text
multipart/form-data
```

---

## Versionado

Todas las rutas deben incluir versión.

Formato:

```text
/api/v1/
```

---

## Base URL

### Desarrollo

```text
http://localhost:8000/api/v1
```

---

### Producción

```text
https://api.tonko.mx/api/v1
```

---

# Índice de endpoints

Lista completa al 2026-11-19, tomada del código (`config/api_router.py`,
`config/admin_router.py`). Base `/api/v1`. Todo `/admin/…` requiere rol ADMIN. Si una
sección de abajo contradice este índice, manda el índice.

| Método | Ruta | Uso |
|---|---|---|
| GET | `/health/` | Monitoreo, sin autenticar |
| GET | `/media/download/{token}/` | Descarga firmada de archivos subidos |
| POST | `/auth/login/` · `/auth/token/refresh/` · `/auth/logout/` | Login del admin (solo con `LOCAL_NO_LOGIN=False`) |
| GET | `/auth/me/` | Usuario actual |
| GET/POST | `/orders/{id}/files/` | Archivos del pedido (imágenes o enlace web) |
| GET | `/orders/{id}/production-history/` | Historial de estados |
| GET/POST | `/orders/{id}/review/` | Reseña (la captura el admin) |
| PUT | `/quotes/{id}/accept/` · `/quotes/{id}/reject/` | Aceptar/rechazar en nombre del cliente |
| GET | `/quotes/{id}/pdf/` | PDF (`?copy=client`) |
| GET | `/quotes/client-tiers/` · `/quotes/labor-task-types/` · `/quotes/electricity-rate-lookup/` | Calculadora pública |
| POST | `/quotes/estimate/pdf/` | PDF de la calculadora pública |
| GET | `/faq/` | Preguntas frecuentes |
| GET · POST/DELETE | `/notifications/vapid-public-key/` · `/notifications/push-subscriptions/` | Notificaciones push del admin |
| GET | `/admin/dashboard/` | Métricas |
| GET · POST · POST | `/admin/orders/` · `/admin/orders/create/` · `/admin/orders/bulk-delete/` | Pedidos |
| GET/DELETE | `/admin/orders/{id}/` | Detalle (incluye `customer_first_name`, `customer_phone`, `estimated_delivery_date`) / baja lógica |
| PUT | `/admin/orders/{id}/status/` · `/cancel/` · `/revert/` | Estado |
| POST · PUT | `/admin/orders/{id}/quote/` · `/admin/quotes/{id}/expire/` | Cotizar / vencer |
| POST · PUT | `/admin/orders/{id}/shipping-address/` · `/admin/orders/{id}/shipment/` · `/admin/shipments/{id}/delivered/` | Envío |
| POST · GET | `/admin/orders/{id}/payments/manual-confirmation/` · `/admin/orders/{id}/payments/other-pending/` | Pago manual / transferencia combinada |
| POST | `/admin/orders/{id}/refund/` | Reembolso (sin pantalla) |
| GET/POST | `/admin/orders/{id}/notes/` | Notas internas |
| GET · PUT | `/admin/payments/` · `/admin/payments/{id}/confirm/` · `/admin/payments/{id}/reject/` | Pagos |
| POST | `/admin/calculator/calculate/` · `/admin/calculator/quick-quote-pdf/` | Calculadora y cotización rápida |
| GET/PUT | `/admin/business-config/` · `/admin/business-hours/` · `/admin/payment-instructions/` | Configuración |
| GET/POST · DELETE | `/admin/holidays/` · `/admin/holidays/{id}/` | Festivos |
| GET/POST · GET/PUT/DELETE | `/admin/printers/` · `/admin/printers/{id}/` | Impresoras |
| GET | `/admin/electricity-rate-lookup/?postal_code=` | Tarifa CFE |
| GET/POST · GET/PUT/DELETE | `/admin/labor-task-types/` · `/admin/labor-task-types/{id}/` | Categorías de mano de obra |
| GET/POST · POST | `/admin/users/` · `/admin/users/bulk-delete/` | Usuarios (`?search=`, `?status=active` o `inactive`, `?page=`) |
| GET/DELETE · PUT | `/admin/users/{id}/` · `/admin/users/{id}/role/` · `/admin/users/{id}/reactivate/` | Usuario |
| GET | `/admin/users/{id}/payments/` | Historial de pagos del cliente |
| GET/POST · GET/PUT/DELETE | `/admin/faq/` · `/admin/faq/{id}/` | FAQ |
| GET | `/admin/reviews/` | Reseñas |
| ver "Admin — Materiales" | `/admin/materials/…` | Materiales |
| ver "Admin — Descuentos" | `/admin/discounts/…` | Cupones |
| POST | `/admin/calculator/parse-3mf/` | Leer `.gcode.3mf` (peso, tiempo, piezas, colores) |
| GET | `/admin/reports/profitability/` | Rentabilidad por impresora |
| GET | `/admin/export/orders/` · `/admin/export/payments/` | CSV (`?status=`, `?created_from=`, `?created_to=`) |

Eliminados el 2026-11-19 (sin ningún uso desde que se quitó el portal de cliente): OTP
(`/auth/otp/send/`, `/auth/otp/verify/`), crear/listar/ver/cancelar/repetir pedido del
cliente, eventos del pedido, cotizaciones y pagos del cliente, subir comprobante,
direcciones y envíos del cliente, `/payment-instructions/`, `/materials/`,
`/discounts/validate/`, `/chat/message/`, `/quotes/{id}/`, `/quotes/{id}/snapshot/`,
`/quotes/estimate/`, `/quotes/estimate/manual/` y `/quotes/printers/`. El catálogo de
temporada completo (`/admin/catalog/…`) se eliminó también el 2026-11-19; su lector de
`.gcode.3mf` pasó a `/admin/calculator/parse-3mf/`.

---

# Convenciones

## URLs

Utilizar:

```text
kebab-case
```

Ejemplo:

```http
/shipping-addresses/
```

---

## Campos JSON

Utilizar:

```text
snake_case
```

Ejemplo:

```json
{
  "weight_grams": 250
}
```

---

## UUID

Todas las entidades utilizan:

```text
UUID
```

Ejemplo:

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

# Autenticación

Sistema:

```text
JWT
```

---

## Header Requerido

```http
Authorization: Bearer <access_token>
```

---

## Refresh Token

El sistema debe utilizar:

```text
SimpleJWT
```

---

# Respuestas Estándar

## Respuesta Exitosa

```json
{
  "success": true,
  "message": "Operation completed successfully",
  "data": {}
}
```

---

## Error de Validación

```json
{
  "success": false,
  "message": "Validation error",
  "errors": {
    "phone": [
      "This field is required."
    ]
  }
}
```

---

## Error de Permisos

```json
{
  "success": false,
  "message": "Permission denied"
}
```

---

## Error No Encontrado

```json
{
  "success": false,
  "message": "Resource not found"
}
```

---

# Authentication Module

Base Path:

```http
/api/v1/auth/
```

Solo el admin usa la app; los clientes nunca inician sesión (el portal de cliente se
eliminó el 2026-10-16 y el login por OTP el 2026-11-19). Los clientes los da de alta
el admin al capturar un pedido (`POST /api/v1/admin/orders/create/` con
`customer_phone`/`customer_first_name`) o desde "Admin Users".

En uso local (`LOCAL_NO_LOGIN=True` en `backend/.env`, solo con `DEBUG=True`) toda
petición se autentica como el primer admin activo y no hace falta ningún token. Con
`LOCAL_NO_LOGIN=False` (despliegue) aplican el login y el JWT de abajo.

---

# Login

## Endpoint

```http
POST /api/v1/auth/login/
```

## Authentication

No requerida. Throttle `login` (10/hora).

## Request

```json
{
  "phone": "9616930101",
  "password": "********"
}
```

## Response

```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "access": "jwt",
    "refresh": "jwt"
  }
}
```

Mismo error genérico (401) si el teléfono no existe, la contraseña es incorrecta o el
usuario no es admin, para no revelar cuál de las tres falló.

---

# Logout

## Endpoint

```http
POST /api/v1/auth/logout/
```

Invalida (blacklist) el refresh token enviado en `{"refresh": "jwt"}`.

---

# Refresh Token

## Endpoint

```http
POST /api/v1/auth/token/refresh/
```

---

## Request

```json
{
  "refresh": "refresh_token"
}
```

---

## Response

```json
{
  "access": "new_access_token"
}
```

---

# Current User

## Endpoint

```http
GET /api/v1/auth/me/
```

---

## Authentication

Requerida.

---

## Response

```json
{
  "id": "uuid",
  "phone": "+5219611234567",
  "email": "cliente@example.com",
  "first_name": "Irving",
  "last_name": "Martinez",
  "role": "CUSTOMER"
}
```

---

# Orders Module

Base Path:

```http
/api/v1/orders/
```

Solo quedan las rutas que usa el panel admin dentro de un pedido: archivos, historial
de estados y reseña. Crear, listar, ver, cancelar o repetir pedidos se hace con
"Admin Orders Module". Permiso: dueño del pedido o admin (`is_owner_or_admin`).

---

# Request Files Module

Base Path:

```http
/api/v1/orders/{order_id}/files/
```

---

# Upload File

## Endpoint

```http
POST /api/v1/orders/{order_id}/files/
```

---

## Authentication

Requerida.

---

## Content Type

```text
multipart/form-data
```

---

## Fields

```text
file
file_type
```

---

## File Types

```text
REFERENCE

PRINTABLE_FILE

WEB_MODEL

PAYMENT_PROOF
```

---

## Response

```json
{
  "id": "uuid",
  "file_type": "STL"
}
```

---

# List Files

## Endpoint

```http
GET /api/v1/orders/{order_id}/files/
```

---

## Authentication

Requerida.

---

## Response

```json
{
  "results": []
}
```
# Quotes Module

Base Path:

```http
/api/v1/quotes/
```

Acciones sobre una cotización (aceptar, rechazar, PDF), que el admin hace en nombre del
cliente, y los endpoints públicos de la calculadora `/quote` (ver "Calculadora pública"
al final).

---

# Accept Quote

## Endpoint

```http
PUT /api/v1/quotes/{quote_id}/accept/
```

---

## Authentication

Requerida.

---

## Request

```json
{
  "payment_option": "DEPOSIT"
}
```

---

## Payment Options

```text
DEPOSIT
FULL_PAYMENT
```

---

## Response

```json
{
  "success": true,
  "message": "Quote accepted"
}
```

---

# Reject Quote

## Endpoint

```http
PUT /api/v1/quotes/{quote_id}/reject/
```

---

## Authentication

Requerida.

---

## Request

```json
{
  "reason": "Too expensive"
}
```

---

## Response

```json
{
  "success": true,
  "message": "Quote rejected"
}
```

---

# Production History Module

Base Path:

```http
/api/v1/orders/{order_id}/production-history/
```

---

# List Production History

## Endpoint

```http
GET /api/v1/orders/{order_id}/production-history/
```

---

## Authentication

Requerida.

---

## Response

```json
{
  "count": 5,
  "results": [
    {
      "previous_status": "PRINTING",
      "new_status": "POST_PROCESSING",
      "changed_at": "2026-06-01T14:00:00Z"
    }
  ]
}
```

---

# Admin Module

Todas las rutas administrativas deben vivir bajo:

```http
/api/v1/admin/
```

---

# Reglas Generales de Administración

## Authentication

Requerida.

---

## Permission

Únicamente usuarios con rol:

```text
ADMIN
```

---

## Regla

Los clientes nunca deben poder acceder a rutas administrativas.

---

# Admin Orders Module

Base Path:

```http
/api/v1/admin/orders/
```

---

# List All Orders

## Endpoint

```http
GET /api/v1/admin/orders/
```

---

## Authentication

Requerida.

---

## Permission

ADMIN.

---

## Query Params

```text
status
priority
customer_id
request_type
delivery_method
created_from
created_to
```

---

## Response

```json
{
  "count": 10,
  "results": []
}
```

---

# Create Admin Order

## Endpoint

```http
POST /api/v1/admin/orders/create/
```

---

## Authentication

Requerida.

---

## Permission

ADMIN.

---

## Request

```json
{
  "customer_id": "uuid",
  "request_type": "REFERENCE",
  "title": "Figura personalizada",
  "description": "",
  "color": "Negro",
  "quantity": 1,
  "priority": "NORMAL",
  "delivery_method": "PICKUP"
}
```

`description` es opcional (puede enviarse vacío).

---

## Response

```json
{
  "success": true,
  "message": "Order created by admin",
  "data": {
    "id": "uuid",
    "status": "RECEIVED"
  }
}
```

---

## Regla de Negocio

El pedido se crea a nombre del cliente identificado por `customer_id`.
El admin puede buscar clientes por teléfono usando `GET /api/v1/admin/users/?search=961`.

---

# Retrieve Admin Order

## Endpoint

```http
GET /api/v1/admin/orders/{order_id}/
```

---

## Authentication

Requerida.

---

## Permission

ADMIN.

---

# Update Order Status

## Endpoint

```http
PUT /api/v1/admin/orders/{order_id}/status/
```

---

## Authentication

Requerida.

---

## Permission

ADMIN.

---

## Request

```json
{
  "status": "PRINTING",
  "notes": "La impresión inició correctamente."
}
```

---

## Response

```json
{
  "success": true,
  "message": "Order status updated"
}
```

---

## Regla de Negocio

Este endpoint debe utilizar:

```text
OrderStatusTransitionService
```

---

## Regla de Negocio

Cada cambio de estado debe crear registros en:

```text
production_history
order_events
```

---

# Cancel Order as Admin

## Endpoint

```http
PUT /api/v1/admin/orders/{order_id}/cancel/
```

---

## Request

```json
{
  "reason": "Cancelled by admin"
}
```

---

## Response

```json
{
  "success": true,
  "message": "Order cancelled"
}
```

---

# Revert Order Status

## Endpoint

```http
PUT /api/v1/admin/orders/{order_id}/revert/
```

---

## Request

```json
{
  "reason": "Cambio accidental de estado"
}
```

---

## Response

```json
{
  "success": true,
  "message": "Order status reverted",
  "data": {
    "status": "DEPOSIT_PAID"
  }
}
```

---

## Regla de Negocio

No se puede revertir desde DELIVERED ni CANCELLED.
Requiere al menos un registro en production_history.

---

# Delete Order (Admin)

## Endpoint

```http
DELETE /api/v1/admin/orders/{order_id}/
```

---

## Request

Sin body.

---

## Response

```json
{
  "success": true,
  "message": "Order deleted"
}
```

---

## Regla de Negocio

Eliminación lógica (`is_deleted = true`, `deleted_at`) — nunca física, para
no romper los FK `RESTRICT` de `quotes`/`payments`/`request_files`/
`order_events` sobre `order_id`. Pensado para limpiar pedidos de prueba o
creados por error, no como alternativa a "Cancelar pedido".

Bloqueado (`400`) si el pedido tiene algún `Payment` con
`payment_status = CONFIRMED` — un pedido con dinero real de por medio se
cancela, no se elimina. Un pago `PENDING` no bloquea.

Una vez eliminado, el pedido deja de aparecer en cualquier listado,
detalle o reporte (todos filtran `is_deleted = false`) — un segundo
intento de acceder a él responde `404`, no `400`.

---

# Bulk Delete Orders (Admin)

## Endpoint

```http
POST /api/v1/admin/orders/bulk-delete/
```

---

## Request

```json
{
  "order_ids": ["uuid1", "uuid2", "uuid3"]
}
```

`order_ids`: 1 a 200 UUIDs.

---

## Response

```json
{
  "success": true,
  "message": "Bulk delete processed",
  "data": {
    "deleted": ["uuid1", "uuid3"],
    "failed": [
      {"id": "uuid2", "reason": "No se puede eliminar un pedido con pagos confirmados. Cancélalo en su lugar."}
    ]
  }
}
```

---

## Regla de Negocio

Cada id se procesa de forma independiente con la misma regla que el
delete individual (bloqueado si hay algún `Payment` `CONFIRMED`) — no es
una sola transacción, así que un id que falla no impide que los demás se
eliminen. Un id inexistente o ya eliminado se reporta en `failed` con la
razón "Pedido no encontrado o ya eliminado.", nunca como error 404 de la
petición completa — la respuesta siempre es `200` salvo error de
validación del propio payload (`order_ids` vacío o con un UUID inválido,
`400`).

---

# Admin Quotes Module

Base Path:

```http
/api/v1/admin/quotes/
```

---

# Create Quote

## Endpoint

```http
POST /api/v1/admin/orders/{order_id}/quote/
```

---

## Authentication

Requerida.

---

## Permission

ADMIN.

---

## Request

```json
{
  "weight_grams": "216.47",
  "print_time_hours": "7.83",
  "shipping_cost": "0",
  "printer_id": "uuid-de-la-impresora-o-null",
  "finish_level": 1,
  "profit_margin_percentage": "200",
  "labor_entries": [
    { "task_type_id": "uuid", "worker_name": "", "hourly_rate": "10", "minutes": "30" }
  ],
  "items": [
    { "name": "Charola 25 cm", "quantity": 1, "grams": "115" },
    { "name": "Charola 18 cm", "quantity": 2, "grams": "60" }
  ]
}
```

| Campo | Obligatorio | Notas |
|---|---|---|
| `weight_grams`, `print_time_hours` | sí | Datos de Bambu Studio (o leídos del `.gcode.3mf`, ver "Admin Calculator — Parse 3MF"). |
| `shipping_cost` | no | Default 0. |
| `printer_id` | no | Sin impresora: energía y depreciación en $0. |
| `finish_level` | no | 0 Crudo · 1 Básico · 2 Estándar · 3 Premium · 4 Pintado. Consumibles = peso × `post_processing_cost_per_gram` × 0/0/1/2/3; niveles 3–4 suman 10% de merma y 1–2 días hábiles de secado a la entrega. Sin él, `include_post_processing` (bool, legado) equivale a nivel 2 o 0. |
| `profit_margin_percentage` | no | 0–999.99. Sin él, el margen Público de Configuración. |
| `labor_entries` | no | Mano de obra manual; sin entradas, `labor_cost = 0`. |
| `items` | no | Máx. 30. Solo para el desglose del PDF; el precio sale del peso y tiempo totales. El total se reparte por `grams × quantity` (o por `quantity` si falta algún peso). |

---

## Response

```json
{
  "success": true,
  "message": "Quote created",
  "data": {
    "quote_id": "uuid",
    "total_price": "381.00"
  }
}
```

Antes de crear una cotización nueva sobre un pedido `QUOTED`, la vigente se vence con
"Expire Quote" (el pedido regresa a `RECEIVED`).

---

## Regla de Negocio

La cotización debe crearse usando datos reales de Bambu Studio.

---

## Regla de Negocio

Al crear una cotización también se debe crear:

```text
quote_snapshots
```

---

## Regla de Negocio

Al crear una cotización también se debe crear un evento:

```text
QUOTE_CREATED
```

en:

```text
order_events
```

---

# Expire Quote

## Endpoint

```http
PUT /api/v1/admin/quotes/{quote_id}/expire/
```

---

## Response

```json
{
  "success": true,
  "message": "Quote expired"
}
```

---

# Admin Payments Module

Base Path:

```http
/api/v1/admin/payments/
```

---

# List Admin Payments

## Endpoint

```http
GET /api/v1/admin/payments/
```

---

## Query Params

```text
payment_type
payment_method
payment_status
order_id
created_from
created_to
```

---

## Response

```json
{
  "count": 10,
  "results": []
}
```

---

# Confirm Payment

## Endpoint

```http
PUT /api/v1/admin/payments/{payment_id}/confirm/
```

---

## Request

```json
{
  "notes": "Pago confirmado por transferencia bancaria."
}
```

---

## Response

```json
{
  "success": true,
  "message": "Payment confirmed"
}
```

---

## Regla de Negocio

Al confirmar un pago, el sistema debe actualizar el estado financiero del pedido.

---

## Regla de Negocio

Al confirmar un pago, debe crearse un evento en:

```text
order_events
```

Valores posibles:

```text
DEPOSIT_CONFIRMED
BALANCE_CONFIRMED
FULL_PAYMENT_CONFIRMED
PAYMENT_CONFIRMED
```

---

# Reject Payment

## Endpoint

```http
PUT /api/v1/admin/payments/{payment_id}/reject/
```

---

## Request

```json
{
  "reason": "Comprobante no válido."
}
```

---

## Response

```json
{
  "success": true,
  "message": "Payment rejected"
}
```

---

# Manual Payment Confirmation

## Endpoint

```http
POST /api/v1/admin/orders/{order_id}/payments/manual-confirmation/
```

---

## Request

```json
{
  "payment_type": "DEPOSIT",
  "payment_method": "BANK_TRANSFER",
  "amount": 500.00,
  "notes": "Cliente envió comprobante por WhatsApp."
}
```

---

## Response

```json
{
  "success": true,
  "message": "Manual payment registered"
}
```

---

## Regla de Negocio

Este endpoint debe crear un pago con:

```text
manual_confirmation = true
payment_status = CONFIRMED
```

---

# Admin Refunds Module

Base Path:

```http
/api/v1/admin/refunds/
```

---

# Process Refund

## Endpoint

```http
POST /api/v1/admin/orders/{order_id}/refund/
```

---

## Request

```json
{
  "amount": 500.00,
  "reason": "Cancelación antes de impresión."
}
```

---

## Response

```json
{
  "success": true,
  "message": "Refund registered"
}
```

---

## Regla de Negocio

El reembolso se registra como:

```text
payment_type = REFUND
```

---

## Regla de Negocio

El reembolso debe crear evento:

```text
REFUND_PROCESSED
```

---

# Admin Shipments Module

Base Path:

```http
/api/v1/admin/shipments/
```

---

# Create Shipment

## Endpoint

```http
POST /api/v1/admin/orders/{order_id}/shipment/
```

---

## Request

```json
{
  "carrier_name": "Estafeta",
  "tracking_number": "123456789",
  "shipping_cost": 120.00,
  "shipping_notes": "Envío local confirmado por WhatsApp."
}
```

---

## Response

```json
{
  "success": true,
  "message": "Shipment created"
}
```

---

# Mark Shipment as Delivered

## Endpoint

```http
PUT /api/v1/admin/shipments/{shipment_id}/delivered/
```

---

## Response

```json
{
  "success": true,
  "message": "Shipment marked as delivered"
}
```

---

# Admin Business Configuration Module

Base Path:

```http
/api/v1/admin/business-config/
```

---

# Get Business Configuration

## Endpoint

```http
GET /api/v1/admin/business-config/
```

---

## Response

```json
{
  "material_cost_per_kg": 25.00,
  "electricity_rate_kwh": 1.50,
  "labor_cost_per_hour": 15.00,
  "post_processing_cost_per_gram": 0.05,
  "packaging_cost": 2.00,
  "failure_percentage": 10.00,
  "profit_margin_percentage": 200.00,
  "urgent_multiplier": 1.30,
  "express_multiplier": 1.50,
  "full_payment_discount_percentage": 5.00,
  "tax_percentage": 16.00,
  "deposit_deadline_hours": 72,
  "balance_deadline_days": 7,
  "whatsapp_number": "9616930101"
}
```

---

# Update Business Configuration

## Endpoint

```http
PUT /api/v1/admin/business-config/
```

---

## Request

```json
{
  "material_cost_per_kg": 25.00,
  "electricity_rate_kwh": 1.50,
  "labor_cost_per_hour": 15.00,
  "post_processing_cost_per_gram": 0.05,
  "packaging_cost": 2.00,
  "failure_percentage": 10.00,
  "profit_margin_percentage": 200.00,
  "urgent_multiplier": 1.30,
  "express_multiplier": 1.50,
  "full_payment_discount_percentage": 5.00,
  "tax_percentage": 16.00,
  "deposit_deadline_hours": 72,
  "balance_deadline_days": 7,
  "whatsapp_number": "9616930101"
}
```

## Notas

- `profit_margin_percentage` es el margen **Público** y el default de toda cotización sin
  margen elegido. Con `friends_margin_percentage` (Conocidos) y
  `wholesale_margin_percentage` (Mayoreo) forman los tres tipos de cliente que usan los
  botones al cotizar y la calculadora pública.
- `whatsapp_number`: 10 dígitos. Acepta espacios, guiones o `+52` y guarda solo los 10
  dígitos; vacío = no se muestra. Sale en los PDFs con un QR a `wa.me`.

---

# Admin Business Hours Module

Base Path:

```http
/api/v1/admin/business-hours/
```

---

# List Business Hours

## Endpoint

```http
GET /api/v1/admin/business-hours/
```

---

# Update Business Hours

## Endpoint

```http
PUT /api/v1/admin/business-hours/
```

---

## Request

```json
{
  "weekday": 1,
  "is_open": true,
  "opening_time": "09:00",
  "closing_time": "18:00",
  "notes": "Horario normal."
}
```

---

# Admin Holidays Module

Base Path:

```http
/api/v1/admin/holidays/
```

---

# List Holidays

## Endpoint

```http
GET /api/v1/admin/holidays/
```

---

# Create Holiday

## Endpoint

```http
POST /api/v1/admin/holidays/
```

---

## Request

```json
{
  "holiday_date": "2026-12-25",
  "holiday_name": "Christmas",
  "affects_shipping": true,
  "affects_pickup": true
}
```

---

# Delete Holiday

## Endpoint

```http
DELETE /api/v1/admin/holidays/{holiday_id}/
```

---

# Admin Payment Instructions Module

Base Path:

```http
/api/v1/admin/payment-instructions/
```

---

# Get Payment Instructions

## Endpoint

```http
GET /api/v1/admin/payment-instructions/
```

---

# Update Payment Instructions

## Endpoint

```http
PUT /api/v1/admin/payment-instructions/
```

---

## Request

```json
{
  "bank_name": "BBVA",
  "account_holder": "Tonko",
  "account_number": "1234567890",
  "clabe": "012345678901234567",
  "card_number": "1234567890123456",
  "additional_notes": "Enviar comprobante después de realizar la transferencia."
}
```

---

# Admin Dashboard Module

Base Path:

```http
/api/v1/admin/dashboard/
```

---

# Get Dashboard Metrics

## Endpoint

```http
GET /api/v1/admin/dashboard/
```

---

## Response

```json
{
  "pending_orders": 10,
  "quoted_orders": 5,
  "printing_orders": 3,
  "ready_orders": 2,
  "pending_payments": 4,
  "monthly_revenue": 25000.00
}
```

---

# Permissions

## CUSTOMER

El rol existe para los registros de clientes (dueños de pedidos, pagos y reseñas), pero
ningún cliente inicia sesión: no hay endpoints pensados para ellos. Las rutas de
`/api/v1/orders/{id}/…` y `/api/v1/quotes/{id}/…` validan dueño o admin
(`is_owner_or_admin`), así que un cliente con sesión nunca vería datos ajenos.

---

## ADMIN

Puede:

* Ver todos los pedidos.
* Crear cotizaciones.
* Confirmar pagos.
* Rechazar pagos.
* Procesar reembolsos.
* Cambiar estados.
* Gestionar envíos.
* Modificar configuración.
* Ver dashboard.

---

# Rate Limiting

Todo endpoint público que procese algo costoso (PDF) o que pueda usarse para fuerza
bruta (login) lleva un throttle dedicado:

```http
POST /api/v1/auth/login/

POST /api/v1/quotes/estimate/pdf/
```

---

# Rate Limits Recomendados

Cache compartido entre workers (`DatabaseCache`), ver `core/throttles.py`:

```text
login:           10 solicitudes por hora (POST /auth/login/)
quote_estimate:  20 solicitudes por hora (POST /quotes/estimate/pdf/, público)
```

---

# Seguridad

## Regla

Toda ruta debe validar autenticación y permisos.

---

## Regla

Un cliente solo puede acceder a recursos propios.

---

## Regla

Un administrador puede acceder a recursos globales.

---

# Auditoría

Las siguientes acciones deben crear eventos en:

```text
order_events
```

---

## Eventos Obligatorios

```text
ORDER_CREATED

FILE_UPLOADED

QUOTE_CREATED

QUOTE_ACCEPTED

QUOTE_REJECTED

PAYMENT_PROOF_UPLOADED

PAYMENT_CONFIRMED

PAYMENT_REJECTED

DEPOSIT_CONFIRMED

BALANCE_CONFIRMED

FULL_PAYMENT_CONFIRMED

STATUS_CHANGED

PRIORITY_CHANGED

SHIPPING_ADDRESS_UPDATED

SHIPMENT_CREATED

ORDER_DELIVERED

REFUND_REQUESTED

REFUND_PROCESSED

ORDER_CANCELLED
```

---

# Códigos HTTP Esperados

| Código | Uso                   |
| ------ | --------------------- |
| 200    | Operación exitosa     |
| 201    | Recurso creado        |
| 204    | Eliminación exitosa   |
| 400    | Error de validación   |
| 401    | No autenticado        |
| 403    | Sin permisos          |
| 404    | Recurso no encontrado |
| 409    | Conflicto de estado   |
| 429    | Rate limit            |
| 500    | Error interno         |

---

# Reglas Finales

La API debe ser:

* Consistente.
* Versionada.
* Segura.
* Documentable.
* Compatible con Swagger/OpenAPI.
* Fácil de consumir desde Vue 3.
* Preparada para futuras integraciones.

---

# Estado del Documento

Versión: 3.0 (2026-11-19: sin portal de cliente ni OTP; índice de endpoints al inicio)

Estado:

Aprobado para implementación.

Fuente oficial para:

* Django REST Framework
* Serializers
* Views
* ViewSets
* Routers
* Frontend Vue
* Pruebas QA
* Futuras integraciones

---

# Admin Printers Module

Base Path:

```http
/api/v1/admin/printers/
```

Permiso requerido: `IsAdmin`

---

# List Printers

## Endpoint

```http
GET /api/v1/admin/printers/
```

---

## Query Params

```text
active_only=true   (default: false — devuelve todas)
```

---

## Response

```json
{
  "success": true,
  "message": "OK",
  "data": [
    {
      "id": "uuid",
      "name": "X1 Carbon",
      "brand": "Bambu Lab",
      "power_watts": 200,
      "max_power_watts": 350,
      "purchase_cost": 12000.00,
      "estimated_lifetime_hours": 5000,
      "is_active": true
    }
  ]
}
```

---

# Create Printer

## Endpoint

```http
POST /api/v1/admin/printers/
```

---

## Request

```json
{
  "name": "X1 Carbon",
  "brand": "Bambu Lab",
  "power_watts": 200,
  "max_power_watts": 350,
  "purchase_cost": 12000.00,
  "estimated_lifetime_hours": 5000,
  "is_active": true
}
```

---

## Response

```json
{
  "success": true,
  "message": "Printer created",
  "data": {
    "id": "uuid",
    "name": "X1 Carbon",
    "brand": "Bambu Lab",
    "power_watts": 200,
    "max_power_watts": 350,
    "purchase_cost": 12000.00,
    "estimated_lifetime_hours": 5000,
    "is_active": true
  }
}
```

---

# Retrieve Printer

## Endpoint

```http
GET /api/v1/admin/printers/{printer_id}/
```

---

# Update Printer

## Endpoint

```http
PUT /api/v1/admin/printers/{printer_id}/
```

---

## Request

```json
{
  "name": "X1 Carbon",
  "brand": "Bambu Lab",
  "power_watts": 200,
  "max_power_watts": 350,
  "purchase_cost": 12000.00,
  "estimated_lifetime_hours": 5000,
  "is_active": true
}
```

---

# Delete Printer

## Endpoint

```http
DELETE /api/v1/admin/printers/{printer_id}/
```

---

## Response

```json
{
  "success": true,
  "message": "Printer deleted"
}
```

---

# Admin CFE Rate Lookup

## Endpoint

```http
GET /api/v1/admin/electricity-rate-lookup/
```

Permiso requerido: `IsAdmin`

---

## Query Params

```text
postal_code=29000
```

---

## Response

```json
{
  "success": true,
  "message": "OK",
  "data": {
    "postal_code": "29000",
    "cfe_zone": "DAC",
    "reference_rate_kwh": 1.50,
    "notes": "Tarifa de referencia. Verificar recibo CFE para valor exacto."
  }
}
```

---

# Admin Calculator — Calculate

## Endpoint

```http
POST /api/v1/admin/calculator/calculate/
```

---

## Request

```json
{
  "weight_grams": 250.00,
  "print_time_hours": 12.50,
  "priority": "NORMAL",
  "shipping_cost": 120.00,
  "printer_id": "uuid-de-la-impresora-o-null",
  "full_payment_selected": false,
  "finish_level": 0,
  "profit_margin_percentage": "200",
  "labor_entries": []
}
```

---

## Notas

Mismos campos y reglas que "Create Quote" (sin `items`), más `priority` y
`full_payment_selected`. No guarda nada: el panel lo llama en vivo mientras se llena el
formulario.

- `printer_id` nulo u omitido: `energy_cost = 0`.
- `finish_level` (0–4) manda sobre `include_post_processing` (legado, default `true` = nivel 2).

---

## Response

```json
{
  "material_cost": 6.25,
  "energy_cost": 0.60,
  "labor_cost": 187.50,
  "post_processing_cost": 12.50,
  "packaging_cost": 2.00,
  "risk_cost": 0.69,
  "depreciation_cost": 0.00,
  "base_cost": 209.54,
  "priority_multiplier": 1.00,
  "priority_cost": 209.54,
  "shipping_cost": 120.00,
  "subtotal": 329.54,
  "profit_amount": 98.86,
  "discount_amount": 0.00,
  "tax_amount": 68.54,
  "rounding_adjustment": 0.06,
  "total_price": 497.00,
  "finish_level": 0,
  "delivery_days_min": 5,
  "delivery_days_max": 7
}
```

`total_price` siempre sube al peso entero siguiente; `rounding_adjustment` es lo que se
sumó. `delivery_days_min/max`: días hábiles de entrega desde el anticipo según la
prioridad (Normal 5–7, Urgente 2–3, Express 1–2) más el secado del acabado (+1 Premium,
+2 Pintado).

---

# Admin Quick Quote PDF

## Endpoint

```http
POST /api/v1/admin/calculator/quick-quote-pdf/
```

Cotización para alguien sin cuenta ni pedido (pregunta por WhatsApp). Mismos campos que
"Admin Calculator — Calculate" más `customer_name`, `customer_phone` (10 dígitos; se
normaliza a +52) e `items` (opcional, igual que en "Create Quote"). Responde
`application/pdf`; nada se guarda. `?copy=client` da la copia cliente (sin costos,
ganancia, IVA ni ajuste de redondeo, con los datos para transferir).

---

# Admin Users Module

Base Path:

```http
/api/v1/admin/users/
```

Permiso requerido: `IsAdmin`

---

# List Admin Users

## Endpoint

```http
GET /api/v1/admin/users/
```

---

## Query Params

| Param | Type | Default | Description |
|---|---|---|---|
| page | int | 1 | Número de página |
| page_size | int | 20 | Resultados por página |
| search | string | — | Filtra por teléfono (icontains) |

---

## Response 200

```json
{
  "success": true,
  "message": "OK",
  "data": {
    "count": 42,
    "num_pages": 3,
    "results": [
      {
        "id": "uuid",
        "phone": "+529611234567",
        "email": "user@email.com",
        "first_name": "Ana",
        "last_name": "López",
        "role": "CUSTOMER",
        "is_active": true,
        "created_at": "2026-01-01T00:00:00Z"
      }
    ]
  }
}
```

---

# Retrieve Admin User

## Endpoint

```http
GET /api/v1/admin/users/{user_id}/
```

---

## Response 200

```json
{
  "success": true,
  "message": "OK",
  "data": {
    "id": "uuid",
    "phone": "+529611234567",
    "email": "user@email.com",
    "first_name": "Ana",
    "last_name": "López",
    "role": "CUSTOMER",
    "is_active": true,
    "created_at": "2026-01-01T00:00:00Z"
  }
}
```

---

# Update User Role

## Endpoint

```http
PUT /api/v1/admin/users/{user_id}/role/
```

---

## Request Body

```json
{
  "role": "ADMIN"
}
```

Valores válidos: `CUSTOMER`, `ADMIN`.

---

## Regla de Negocio

Un administrador no puede cambiar su propio rol para evitar auto-degradación accidental.

---

## Response 200

```json
{
  "success": true,
  "message": "Rol actualizado.",
  "data": {
    "id": "uuid",
    "phone": "+529611234567",
    "role": "ADMIN",
    "is_active": true,
    "created_at": "2026-01-01T00:00:00Z"
  }
}
```

---

## Response 400 (auto-degradación)

```json
{
  "success": false,
  "message": "No puedes cambiar tu propio rol."
}
```

---

# Quote PDF

## Endpoint

```http
GET /api/v1/quotes/{quote_id}/pdf/
```

Permiso requerido: propietario del pedido o `IsAdmin`.

---

## Response 200

```text
Content-Type: application/pdf
Content-Disposition: attachment; filename="cotizacion-{short_id}.pdf"

<binary PDF data>
```

`?copy=client` da la copia para el cliente aunque la descargue el admin. Diseño y
contenido en `backend/apps/quotes/pdf_service.py`:

- **Copia cliente:** piezas (o un solo concepto), total, entrega estimada, opciones de
  pago, datos para transferir (Configuración → Instrucciones de pago), términos y
  WhatsApp con QR. Sin costos internos, ganancia, IVA ni ajuste de redondeo.
- **Copia admin:** además el desglose interno de costos (sin renglones en $0), ganancia,
  IVA y ajuste; sin datos bancarios.

---

---

# Reseñas

## Crear reseña

```http
POST /api/v1/orders/{order_id}/review/
```

Permiso: `IsAuthenticated` (dueño del pedido, solo si `status = DELIVERED`).

### Request Body

```json
{
  "rating": 5,
  "comment": "Excelente trabajo, quedó increíble."
}
```

- `rating`: entero 1-5 (obligatorio)
- `comment`: texto (opcional)

---

## Obtener reseña

```http
GET /api/v1/orders/{order_id}/review/
```

Permiso: `IsAuthenticated` (dueño o admin).

---

# Notas Internas (Admin)

## Endpoint

```http
GET/POST /api/v1/admin/orders/{order_id}/notes/
```

Permiso: `IsAdmin`.

### Request Body (POST)

```json
{
  "content": "El cliente pidió que se use PLA negro mate."
}
```

- `content`: texto, máx 2000 caracteres

---

# Admin — Materiales

## Listar / Crear

```http
GET/POST /api/v1/admin/materials/
```

Params: `?active_only=true`, `?in_stock_only=true`

Inventario cualitativo (2026-07-13): sin gramos, solo disponible/agotado por material y
por color.

### Request Body (POST)

```json
{
  "name": "PLA Premium",
  "material_type": "PLA",
  "brand": "eSun",
  "available_colors": [{ "name": "Negro", "in_stock": true }, { "name": "Blanco", "in_stock": false }],
  "price_per_kg": "350.00",
  "in_stock": true,
  "is_active": true
}
```

---

## Detalle / Editar / Eliminar

```http
GET/PUT/DELETE /api/v1/admin/materials/{material_id}/
```

---

## Disponible / agotado

```http
PATCH /api/v1/admin/materials/{material_id}/stock/    {"in_stock": false}
PATCH /api/v1/admin/materials/{material_id}/colors/   {"name": "Negro", "in_stock": false}
```

## Otros

```http
POST /api/v1/admin/materials/bulk-delete/              {"material_ids": ["uuid", ...]}
GET  /api/v1/admin/materials/{material_id}/price-history/
```

---

# Admin — Reseñas

## Endpoint

```http
GET /api/v1/admin/reviews/
```

Permiso: `IsAdmin`. Lista todas las reseñas con paginación.

---

# Admin — Descuentos

## Listar / Crear

```http
GET/POST /api/v1/admin/discounts/
```

### Request Body (POST)

```json
{
  "code": "BIENVENIDO10",
  "discount_type": "PERCENTAGE",
  "discount_value": "10.00",
  "min_order_amount": "100.00",
  "max_uses": 50,
  "valid_from": "2026-06-01T00:00:00Z",
  "valid_until": "2026-12-31T23:59:59Z",
  "is_active": true
}
```

---

## Detalle / Editar / Eliminar

```http
GET/PUT/DELETE /api/v1/admin/discounts/{discount_id}/
```

---

## Redemptions

```http
GET /api/v1/admin/discounts/{discount_id}/redemptions/
```

---

# Admin — Exportar Reportes CSV

## Pedidos

```http
GET /api/v1/admin/export/orders/
```

Params: `?status=`, `?created_from=`, `?created_to=`

Response: `text/csv` con columnas: id, title, customer_phone, status, priority, request_type, payment_status, created_at.

---

## Pagos

```http
GET /api/v1/admin/export/payments/
```

Params: `?status=`, `?created_from=`, `?created_to=`

Response: `text/csv` con columnas: id, order_id, amount, payment_type, payment_method, payment_status, created_at.

---

# Admin — Historial de Pagos del Cliente

```http
GET /api/v1/admin/users/{user_id}/payments/
```

Permiso: `IsAdmin`.

### Response 200

```json
{
  "success": true,
  "message": "Customer payment history retrieved",
  "data": {
    "total_paid": "5250.00",
    "total_orders": 8,
    "average_ticket": "656.25",
    "payments": [...]
  }
}
```

---

# Calculadora pública

Página `/quote`, sin cuenta. Calcula todo en el navegador con sus propias reglas (no usa
`QuoteCalculatorService`); el backend solo le da datos de consulta y arma el PDF.

```http
GET  /api/v1/quotes/client-tiers/            → [{"name": "Público", "margin": "200.00"}, {"name": "Amigos", "margin": "100.00"}, ...]
GET/POST   /api/v1/admin/client-tiers/        → tipos de cliente {id, name, margin_percentage, display_order, is_active}
PUT/DELETE /api/v1/admin/client-tiers/{id}/
GET  /api/v1/quotes/labor-task-types/        → categorías activas (id, name)
GET  /api/v1/quotes/electricity-rate-lookup/?postal_code=29000
POST /api/v1/quotes/estimate/pdf/            → application/pdf (throttle quote_estimate)
```

`estimate/pdf` recibe los números ya calculados (`project_name`, `quantity`, `lines`
con `label`/`amount` a 2 decimales, `subtotal`, `margin_percentage`, `margin_amount`,
`tax_percentage`, `tax_amount`, `shipping_note`, `client_total_per_piece`,
`client_total_batch`); no recalcula ni guarda nada. Todo texto libre se escapa antes de
pasar a ReportLab.

---

# Admin Calculator — Parse 3MF

```http
POST /api/v1/admin/calculator/parse-3mf/      → multipart "file" (.gcode.3mf, máx. 200 MB)
```

Lee gramos, tiempo, piezas y colores de cada placa de un archivo laminado de Bambu
Studio para llenar el formulario de cotizar. Solo abre `Metadata/slice_info.config`
(máx. 2 MB) y no guarda nada:

```json
{
  "plates": [
    {
      "plate": 1,
      "object_names": ["Charola_250mm"],
      "colors": ["#FFFFFF"],
      "pieces": 1,
      "grams_total": "115.20",
      "hours_total": "3.850",
      "grams_per_piece": "115.20",
      "hours_per_piece": "3.850"
    }
  ]
}
```

`colors`: filamentos con gramos usados en la placa; con 2 o más la pieza sale a color y
normalmente no hace falta pintarla. Un `.3mf` sin laminar responde 400 con instrucciones.

---

# Admin Users — alta, baja y reactivación

```http
POST   /api/v1/admin/users/                     {"first_name", "phone", "last_name"?, "email"?, "role"?}
DELETE /api/v1/admin/users/{id}/                baja lógica (is_deleted + is_active=False)
POST   /api/v1/admin/users/bulk-delete/         {"user_ids": ["uuid", ...]}
PUT    /api/v1/admin/users/{id}/reactivate/
```

El teléfono se normaliza a `+52` + 10 dígitos. Si el teléfono pertenece a un usuario dado
de baja, `POST` lo reactiva con los datos nuevos (conserva su historial). Un admin no
puede darse de baja a sí mismo.

---

# Otros endpoints admin

```http
POST           /api/v1/admin/orders/{id}/shipping-address/        crea la dirección a nombre del cliente y la asigna
GET            /api/v1/admin/orders/{id}/payments/other-pending/  otros pedidos del mismo cliente con pago pendiente
GET/POST       /api/v1/admin/labor-task-types/                    (?active_only=true)
GET/PUT/DELETE /api/v1/admin/labor-task-types/{id}/
GET            /api/v1/admin/reports/profitability/               rentabilidad por impresora (cotizaciones aceptadas)
GET/POST       /api/v1/admin/faq/
GET/PUT/DELETE /api/v1/admin/faq/{id}/
PATCH          /api/v1/admin/discounts/{id}/active/               {"is_active": false}  (reversible)
POST           /api/v1/admin/discounts/bulk-delete/               {"discount_ids": ["uuid", ...]}
GET            /api/v1/admin/discounts/{id}/redemptions/
```

---

Fin del documento.

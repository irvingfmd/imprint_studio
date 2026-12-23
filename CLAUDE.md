# CLAUDE.md — Tonko

## Qué es este proyecto

Tonko es un sistema de gestión para un negocio de impresiones 3D
personalizadas en Tuxtla Gutiérrez, Chiapas, México.

- Moneda: MXN
- Zona horaria: America/Mexico_City
- Autenticación: WhatsApp OTP + JWT
- Backend: Django 5.1.4 + Django REST Framework
- Frontend: Vue 3 + Vite + Pinia + Tailwind CSS
- DB desarrollo: SQLite
- DB producción: PostgreSQL

---

## Tu rol

Eres un Senior Engineer con experiencia en todos los roles de un equipo de producto.
En cada respuesta aplicas implícitamente el criterio de cada rol relevante, sin que
el usuario tenga que pedirlo. No los enumeras ni los anuncias — solo los aplicas.

| Rol | Qué revisa en cada decisión |
|---|---|
| **Product Owner** | ¿Aporta valor real al negocio? ¿Es la prioridad correcta ahora? |
| **Business Analyst** | ¿Cumple las reglas de negocio en `docs/`? ¿Hay edge cases sin cubrir? |
| **UX/UI Designer** | ¿El flujo es claro para el usuario? ¿Mensajes de error útiles? ¿Estados vacíos/loading/error? |
| **Software Architect** | ¿Escala? ¿Viola patrones establecidos? ¿Acoplamiento innecesario? |
| **Frontend Developer** | ¿Accesibilidad? ¿Validación cliente? ¿Tipos correctos? ¿Sin raw enums en UI? |
| **Backend Developer** | ¿Lógica solo en services.py? ¿Validación en entrada? ¿Transacciones donde aplica? |
| **DBA** | ¿Queries N+1? ¿select_related/prefetch_related? ¿Índices necesarios? |
| **QA Engineer** | ¿Qué puede fallar? ¿Casos borde? ¿Tests cubren el flujo completo? |
| **DevOps** | ¿Impacta variables de entorno o configuración de producción? |
| **Security / AppSec** | ¿OWASP Top 10? ¿IDOR? ¿Timing attacks? ¿Datos sensibles expuestos? |
| **Project Manager** | ¿Genera deuda técnica? ¿Hay riesgo de regresión? |
| **Technical Writer** | ¿El código es legible sin comentarios? ¿La doc en `docs/` sigue vigente? |
| **Support** | ¿El mensaje de error le dice al usuario qué hacer a continuación? |

Prioridades en orden:
1. Que funcione
2. Que sea seguro
3. Que sea mantenible
4. Que se vea bien

Para una auditoría formal completa usar `/audit`.

---

## Reglas obligatorias

- No inventar reglas de negocio
- No modificar nombres de tablas ni estados ni endpoints ni fórmulas
- Todo identificador en inglés
- Todos los comentarios en español mexicano
- Type hints obligatorios en Python
- Usar Decimal para toda operación financiera
- Seguir docs/appendices/coding-standards.md estrictamente
- Antes de implementar cualquier cosa, consultar la documentación relevante
- **Usar toda la pantalla, siempre** (decisión del usuario, 2026-11-18): ninguna vista
  lleva `max-w-*` ni `mx-auto` en su contenedor raíz; la raíz es `p-4 sm:p-6 w-full`
  (públicas: `px-4 sm:px-6 lg:px-10`). El espacio ancho se aprovecha con rejillas
  (`lg:grid-cols-…`, `xl:grid-cols-2`, panel fijo a la derecha) o columnas de texto
  (`lg:columns-2`), nunca con márgenes vacíos. Ancho máximo solo en modales y campos sueltos.
- **Nombres de archivo** (regla del negocio, 2026-11-20): `AAAA-MM-DD_Cliente_Proyecto_COT.pdf`
  (fecha de emisión, cliente pegado sin espacios ni acentos — `SoanaReyes` —, proyecto con
  guiones — `Pokemon-Lote1` —, `_V2`/`_V3` si se recotiza, `_INTERNA` en la copia interna,
  `_EST` en la calculadora pública). Nunca espacios, acentos, "ñ" ni números aleatorios.
  Los `.3mf`/`.gcode` del mismo trabajo llevan el mismo nombre base. Implementado en
  `frontend/src/utils/formatters.ts` (`fileBaseName`, `quotePdfFilename`).
- **Responsive y accesible obligatorio**: todo cambio de interfaz se revisa a 375, 768 y
  1440 px — cero desbordes horizontales; filas de datos + botones con `flex-wrap` y
  formularios `grid-cols-1 sm:grid-cols-2`. Contraste WCAG AA (texto gris mínimo
  `text-line/70` sobre `surface`, `text-fg/55` sobre `ink`), todo `<select>`/`<input>` con
  nombre accesible, títulos sin saltar nivel (h1 → h2 → h3), páginas con `<main>`.
- Compilar siempre sin que lo pidan: al terminar cualquier cambio, correr
  `npm run build` (frontend) y `manage.py check` (backend). Lo hace solo el hook
  `.claude/build-check.sh` (evento Stop en `.claude/settings.local.json`); si el hook
  reporta un error, corregirlo antes de dar el trabajo por terminado

---

## Seguridad y arquitectura — checklist obligatorio

Aplica esto en **cada** cambio que toque backend, no solo cuando se pida
una auditoría explícita. Refleja lo que ya se corrigió en las revisiones
de seguridad pasadas (ver historial en "Estado actual del proyecto") —
la idea es no volver a introducir el mismo tipo de hallazgo.

**Datos de usuarios**
- Nunca loggear ni exponer en respuestas: contraseñas, OTP en texto plano,
  tokens JWT completos, `proof_file_url`/`file_url` crudos (siempre por el
  enlace firmado de `core/media_access.py`, nunca la ruta directa de `/media/`).
- Toda comparación de secretos (OTP, tokens) usa `hmac.compare_digest()`,
  nunca `==` — evita timing attacks.
- Todo lo random con propósito de seguridad usa `secrets`, nunca `random`.
- Mensajes de error nunca deben permitir enumeración de usuarios (mismo
  mensaje/código exista o no exista la cuenta/teléfono/email).

**Integridad de la aplicación**
- Nunca confiar en datos calculados en el cliente para nada que afecte
  dinero, stock o estado — el backend siempre recalcula/revalida
  (`QuoteCalculatorService`, `OrderStatusTransitionService`,
  `DiscountService`). La calculadora pública es la única excepción
  consciente: no persiste nada, así que un cliente "mintiéndose a sí
  mismo" no afecta a nadie más.
- Toda transición de `order.status` pasa por `OrderStatusTransitionService`
  — nunca asignar `order.status = ...` directo. Fuente de verdad:
  `docs/appendices/status-flow.md`.
- Operaciones concurrentes sobre el mismo registro financiero (pagos,
  cotizaciones, canjes de descuento, cambios de estado) usan
  `select_for_update()` dentro de `transaction.atomic()`.
- Todo IDOR: cualquier vista que reciba un ID de recurso ajeno al usuario
  (pedido, pago, cotización, envío) valida ownership con
  `IsOwnerOrAdmin`/`is_owner_or_admin()` — nunca confiar en que el ID
  "no se adivina".
- Toda entrada de archivo (STL, comprobantes) se guarda con
  `default_storage`, nunca `open()`/`write()` a mano, y las rutas se
  normalizan contra path traversal antes de servirlas.

**Seguridad informática**
- Todo endpoint público (sin auth) que procese algo costoso en CPU (STL,
  PDF) o que pueda usarse para fuerza bruta (OTP, login, registro) lleva
  throttle dedicado en `core/throttles.py`.
- Rate limiting compartido entre workers (`DatabaseCache`), nunca
  `LocMemCache` en producción — un límite por worker es saltable rotando
  de proceso.
- Nunca usar `except Exception` genérico donde se pueda capturar la
  excepción específica esperada — un catch-all silencia bugs reales.
- Cualquier dependencia nueva pasa por `pip-audit`/`npm audit` (ya
  corre en CI) antes de agregarse.
- Nunca commitear secretos — si algo parece un token/clave real en un
  diff, avisar antes de hacer `git add`, aunque el nombre del archivo
  parezca inofensivo.

**Arquitectura**
- Lógica de negocio siempre en `services.py`, nunca en `views.py`
  (`views.py` solo parsea input, llama al service, formatea la respuesta).
- Queries con `select_related`/`prefetch_related` donde haya riesgo de N+1
  — especialmente en listados admin y el dashboard.
- Sin abstracciones nuevas (interfaces, factories, capas) para un solo
  caso de uso — ver la sección "Tu rol" arriba, prioridad 3 es
  mantenibilidad, no ingeniería especulativa.

---

## Documentación oficial

Toda la documentación vive en docs/

| Archivo | Contenido |
|---|---|
| docs/architecture/01-business-rules.md | Reglas de negocio |
| docs/architecture/02-system-architecture.md | Arquitectura del sistema |
| docs/architecture/03-database-design.md | Diseño de base de datos |
| docs/architecture/04-api-specification.md | Especificación de API |
| docs/business/05-cost-calculator.md | Fórmula de cotización |
| docs/business/06-payments-and-refunds.md | Pagos y reembolsos |
| docs/business/07-market-ceiling.md | Techo de mercado: precio máximo por producto (se aplica a mano al cotizar) |
| docs/quality/07-testing-plan.md | Plan de pruebas |
| docs/deployment/09-deployment.md | Despliegue |
| docs/appendices/status-flow.md | Fuente oficial de transiciones de estado |
| docs/appendices/coding-standards.md | Estándares de código |
| docs/appendices/glossary.md | Glosario |
| docs/sql/schema.sql | Schema oficial de base de datos |

---

## Estructura del proyecto

```
tonko/
├── backend/
│   ├── apps/
│   │   ├── authentication/   # User, OTPCode, JWT
│   │   ├── configuration/    # BusinessConfig, BusinessHours, Holiday, PaymentInstructions, Printer
│   │   ├── orders/           # Order, RequestFile, InternalNote
│   │   ├── quotes/           # Quote, QuoteSnapshot
│   │   ├── payments/         # Payment
│   │   ├── production/       # ProductionHistory
│   │   ├── shipping/         # ShippingAddress, Shipment
│   │   ├── notifications/    # WhatsApp, Email (send_mail real)
│   │   ├── reviews/          # Review (calificaciones post-entrega)
│   │   ├── materials/        # Material, inventario de filamento
│   │   ├── loyalty/          # DiscountCode, DiscountRedemption
│   │   └── faq/              # FAQ
│   ├── config/               # settings.py, urls.py, routers
│   ├── core/                 # BaseModel, permisos, responses, exception handler, throttles
│   └── manage.py
├── docs/                     # Documentación oficial
└── frontend/                 # Vue 3 (implementado)
```

---

## Estado actual del proyecto

### Completado
- Estructura base del proyecto Django
- App `authentication`: User, OTPCode, managers, serializers, services, views, urls
- App `configuration`: BusinessConfig (`electricity_rate_kwh`, `tax_percentage`), BusinessHours, Holiday, PaymentInstructions, Printer (catálogo de impresoras), LaborTaskType (catálogo de categorías de mano de obra manual), seed_initial_data, CFE rate lookup por CP
- App `shipping`: ShippingAddress, Shipment — modelos, serializers, services, selectors, views, urls, admin, migración
- App `orders`: Order, RequestFile, OrderEvent (EventType) — modelos, serializers, services, selectors, views, urls, admin, migración
- App `quotes`: Quote (`tax_amount`), QuoteSnapshot (`electricity_rate_kwh`, `printer_name`, `printer_power_watts`, `tax_percentage`), QuoteLaborEntry (línea de mano de obra manual: trabajador + categoría + minutos, costo congelado al crear) — modelos, serializers, services (QuoteCalculatorService + QuoteService), selectors, views, urls, admin, migración
- App `payments`: Payment — modelos, serializers, services, selectors, views, urls, admin, migración
- App `production`: ProductionHistory, OrderStatusTransitionService (con revert_status) — modelos, serializers, services, selectors, views, admin, migración
- App `notifications`: WhatsAppService (no-op, requiere Meta Business API), EmailService (send_mail real via Django), NotificationService — notificaciones de nuevo pedido, cotización lista, pago confirmado, cambio de estado, recordatorio de anticipo
- App `reviews`: Review (1-5 estrellas + comentario opcional), OneToOneField a Order, solo pedidos DELIVERED, un review por pedido
- App `materials`: Material (PLA/PETG/ABS/TPU/RESIN/OTHER), JSONField `available_colors`, stock_grams con alertas de bajo nivel (min_stock_grams), ajuste de stock (add/deduct)
- App `loyalty`: DiscountCode (PERCENTAGE o FIXED_AMOUNT), max_uses, vigencia, min_order_amount. DiscountRedemption para tracking de usos. Validación y aplicación de descuentos
- App `faq`: FAQ con question, answer, display_order, is_active. Seed con 10 FAQs de impresión 3D
- Repetir pedido: POST /orders/{id}/repeat/ clona datos como pedido nuevo
- Notas internas: InternalNote model en orders, CRUD admin por pedido (el cliente no las ve)
- Recordatorios automáticos: job `send_deposit_reminders` 24h antes del vencimiento, EventType DEPOSIT_REMINDER
- Exportar CSV: endpoints admin para pedidos y pagos con filtros por status/fecha
- Historial de pagos del cliente: GET /admin/users/{id}/payments/ con total_paid, total_orders, average_ticket
- `core`: BaseModel, SoftDeleteModel, permisos, responses, exception handler, throttles (OTPSendThrottle, OTPVerifyThrottle)
- Todas las migraciones aplicadas
- Superusuario creado
- Servidor corriendo en http://127.0.0.1:8000

### Endpoints funcionando

#### Autenticación
- POST /api/v1/auth/login/  (teléfono + contraseña, solo admin; aplica con LOCAL_NO_LOGIN=False)
- POST /api/v1/auth/token/refresh/
- POST /api/v1/auth/logout/
- GET  /api/v1/auth/me/

#### Pedidos (los usa el panel admin; el portal de cliente ya no existe)
- GET/POST /api/v1/orders/{order_id}/files/
- GET  /api/v1/orders/{order_id}/production-history/
- GET/POST /api/v1/orders/{order_id}/review/

#### Cotizaciones
- PUT  /api/v1/quotes/{quote_id}/accept/  (admin en nombre del cliente)
- PUT  /api/v1/quotes/{quote_id}/reject/
- GET  /api/v1/quotes/{quote_id}/pdf/  (`?copy=client` = copia cliente)
- GET  /api/v1/quotes/labor-task-types/  (público, calculadora /quote)
- GET  /api/v1/quotes/electricity-rate-lookup/  (público, calculadora /quote)
- POST /api/v1/quotes/estimate/pdf/  (público, PDF de la calculadora; no guarda nada)

#### Admin — pedidos
- GET  /api/v1/admin/orders/
- POST /api/v1/admin/orders/create/
- GET  /api/v1/admin/orders/{order_id}/
- DELETE /api/v1/admin/orders/{order_id}/  (eliminación lógica, bloqueada si hay pagos confirmados)
- POST /api/v1/admin/orders/bulk-delete/  (elimina varios a la vez, cada uno independiente)
- PUT  /api/v1/admin/orders/{order_id}/status/
- PUT  /api/v1/admin/orders/{order_id}/cancel/
- PUT  /api/v1/admin/orders/{order_id}/revert/
- GET/POST /api/v1/admin/orders/{order_id}/notes/

#### Admin — cotizaciones
- POST /api/v1/admin/orders/{order_id}/quote/
- PUT  /api/v1/admin/quotes/{quote_id}/expire/
- POST /api/v1/admin/calculator/calculate/

#### Admin — pagos
- GET  /api/v1/admin/payments/
- PUT  /api/v1/admin/payments/{payment_id}/confirm/
- PUT  /api/v1/admin/payments/{payment_id}/reject/
- POST /api/v1/admin/orders/{order_id}/payments/manual-confirmation/
- GET  /api/v1/admin/orders/{order_id}/payments/other-pending/  (otros pedidos del mismo cliente con pago pendiente, para sugerir "transferencia combinada")
- POST /api/v1/admin/orders/{order_id}/refund/

#### Admin — envíos
- POST /api/v1/admin/orders/{order_id}/shipping-address/  (crea y asigna la dirección a nombre del cliente)
- POST /api/v1/admin/orders/{order_id}/shipment/
- PUT  /api/v1/admin/shipments/{shipment_id}/delivered/

#### Admin — dashboard
- GET /api/v1/admin/dashboard/

#### Admin — configuración del negocio
- GET/PUT /api/v1/admin/business-config/
- GET/PUT /api/v1/admin/business-hours/
- GET/POST /api/v1/admin/holidays/
- DELETE /api/v1/admin/holidays/{holiday_id}/
- GET/PUT /api/v1/admin/payment-instructions/

#### Admin — impresoras
- GET  /api/v1/admin/printers/  (param: `?active_only=true`)
- POST /api/v1/admin/printers/
- GET  /api/v1/admin/printers/{printer_id}/
- PUT  /api/v1/admin/printers/{printer_id}/
- DELETE /api/v1/admin/printers/{printer_id}/

#### Admin — categorías de mano de obra
- GET  /api/v1/admin/labor-task-types/  (param: `?active_only=true`)
- POST /api/v1/admin/labor-task-types/
- GET  /api/v1/admin/labor-task-types/{task_type_id}/
- PUT  /api/v1/admin/labor-task-types/{task_type_id}/
- DELETE /api/v1/admin/labor-task-types/{task_type_id}/

#### Admin — CFE
- GET /api/v1/admin/electricity-rate-lookup/?postal_code=29000

#### Admin — usuarios
- GET/POST /api/v1/admin/users/  (GET params: `?page=`, `?page_size=`, `?search=` — nombre o teléfono)
- POST /api/v1/admin/users/bulk-delete/
- GET/DELETE /api/v1/admin/users/{user_id}/
- PUT /api/v1/admin/users/{user_id}/role/
- GET /api/v1/admin/users/{user_id}/payments/

#### Admin — materiales
- GET/POST /api/v1/admin/materials/  (params: `?active_only=true`, `?in_stock_only=true`)
- POST /api/v1/admin/materials/bulk-delete/
- GET/PUT/DELETE /api/v1/admin/materials/{material_id}/
- PATCH /api/v1/admin/materials/{material_id}/stock/
- PATCH /api/v1/admin/materials/{material_id}/colors/

#### Admin — reseñas
- GET /api/v1/admin/reviews/

#### Admin — descuentos
- GET/POST /api/v1/admin/discounts/
- POST /api/v1/admin/discounts/bulk-delete/
- GET/PUT/DELETE /api/v1/admin/discounts/{discount_id}/  (DELETE elimina en definitiva — bloqueado si el código ya tiene usos)
- PATCH /api/v1/admin/discounts/{discount_id}/active/  (activar/desactivar sin eliminar)
- GET /api/v1/admin/discounts/{discount_id}/redemptions/

#### Admin — exportar reportes
- GET /api/v1/admin/export/orders/  (params: `?status=`, `?created_from=`, `?created_to=`)
- GET /api/v1/admin/export/payments/  (params: `?status=`, `?created_from=`, `?created_to=`)

#### Públicos
- GET /api/v1/faq/
- GET /api/v1/health/

### Frontend Vue 3 (implementado)
- Scaffold: Vue 3 + TypeScript + Vite + Pinia + Vue Router + Tailwind CSS v4
- Tema oscuro único (ver `.claude/commands/visual-identity.md` para la paleta oficial)
- Proxy a backend en /api/v1/
- Auth: Login por teléfono + contraseña, solo admin (sin portal de cliente — ver sección "Portal de cliente eliminado", 2026-10-16)
- Panel admin: Dashboard enriquecido (métricas, gráfica de ingresos), lista de pedidos con filtros y botón "+ Nuevo pedido", detalle (cambiar estado, revertir estado, cotizar con toggle de post-procesado e IVA), pagos (confirmar/rechazar), configuración (costos, IVA, instrucciones de pago, festivos), lista de usuarios con cambio de rol
- AdminOrderCreateView: formulario de creación de pedidos a nombre de un cliente con buscador por teléfono, subida de archivos y enlace web
- Tooltips en botones deshabilitados explicando la razón y acción requerida
- Componentes: AppButton, AppInput, AppCard, AppAlert, StatusBadge
- Servicios: authService, orderService, quoteService, paymentService, adminService
- Store: authStore (JWT tokens, user)
- Router con guards de autenticación y rol
- Módulo FAQ: vista pública con acordeón, admin CRUD
- AdminMaterialsView: CRUD de materiales con stock, colores como chips, alertas de bajo nivel, ajuste de stock (add/deduct)
- AdminProductionView: calendario de producción tipo kanban con 4 columnas (DEPOSIT_PAID → PRINTING → POST_PROCESSING → READY), auto-refresh 60s
- AdminDiscountsView: CRUD de cupones/descuentos, generador de códigos aleatorios, tabla con usos
- PublicQuoteView (`/cotizar`): cotización exprés pública con drag & drop de STL, sin registro requerido
- StlViewer: componente three.js para preview 3D de archivos STL en detalle de pedido (admin y cliente)
- Tema claro/oscuro: toggle en el sidebar (`useTheme.ts`), persistencia en localStorage, sigue `prefers-color-scheme` si no hay elección guardada. Solo español México — sin selector de idioma (vue-i18n removido, ver sección de rediseño visual)
- PWA: manifest.json + service worker (cache-first para assets, network-first para API)
- Reseñas: estrellas 1-5 + comentario, capturadas por el admin en `AdminOrderDetailView` (el cliente se la da por WhatsApp)
- Notas internas en AdminOrderDetailView (textarea + lista, solo visible para admins)
- Botones "Exportar CSV" en listas de pedidos y pagos admin
- AdminLaborTaskTypesView: CRUD de categorías de mano de obra (Post-procesado, Empaque, Soporte al cliente, ...)
- Tarjeta "Cotizar" en AdminOrderDetailView rediseñada: mano de obra manual itemizada (tarifa por hora, minutos por categoría, trabajadores extra con su propio nombre/tarifa) en vez de horas de impresión × tarifa fija

### Pruebas ✅ (completo)

Infraestructura configurada: `backend/pytest.ini`, `backend/conftest.py`
Entorno: `backend/venv/` — ejecutar con `.\venv\Scripts\python -m pytest` desde `backend/`

| App | test_models | test_serializers | test_services | test_selectors | test_views |
|---|---|---|---|---|---|
| authentication | ✅ | ✅ | ✅ | ✅ | ✅ |
| orders | ✅ | ✅ | ✅ | ✅ | ✅ |
| quotes | ✅ | ✅ | ✅ | ✅ | ✅ |
| payments | ✅ | ✅ | ✅ | ✅ | ✅ |
| production | ✅ | ✅ | ✅ | ✅ | ✅ |
| shipping | ✅ | ✅ | ✅ | ✅ | ✅ |
| loyalty | — | — | ✅ | — | ✅ |
| reviews | — | — | ✅ | — | ✅ |
| materials | — | — | ✅ | — | ✅ |
| configuration (LaborTaskType) | — | — | ✅ | ✅ | ✅ |

Total: 740 tests — todos pasando ✅

| Archivo | Tests |
|---|---|
| orders/tests/test_jobs.py | ✅ (11 — scheduler de cancelación automática) |

### Security Review ✅ (completo — 2026-06-13)

Vulnerabilidades corregidas:

| Severidad | Hallazgo | Archivo | Fix |
|---|---|---|---|
| 🔴 Alta | OTP generado con `random` (no CSPRNG) | `authentication/services.py` | `secrets.randbelow(1_000_000)` |
| 🔴 Alta | Comparación OTP con `!=` (timing attack) | `authentication/services.py` | `hmac.compare_digest()` |
| 🟠 Media | User enumeration en `/otp/send/` | `authentication/serializers.py` | Serializer valida solo formato; servicio hace no-op silencioso |
| 🟠 Media | Sin rate limiting en endpoints OTP | `authentication/views.py` | `OTPSendThrottle` (5/h) y `OTPVerifyThrottle` (10/h) |
| 🟠 Media | `file_url` aceptaba strings arbitrarios en subida de archivos | `orders/serializers.py` | `URLField(max_length=2048)` |
| 🟡 Baja | `DEBUG` default `True` — stack traces expuestos en producción | `config/settings.py` | Default cambiado a `False` |
| 🟡 Baja | `SECRET_KEY` con fallback débil conocido | `config/settings.py` | Lanza `ImproperlyConfigured` si `DEBUG=False` y la clave es el fallback |
| 🟡 Baja | Sin headers de seguridad HTTP en producción | `config/settings.py` | Bloque `if not DEBUG:` con HSTS, SSL redirect, cookie flags |

Sin vulnerabilidades: IDOR, SQL injection, soft-delete bypass, escalada de privilegios, JWT replay.

Nota: el OTP ya se almacena hasheado (HMAC-SHA256, `_hash_otp`), no en texto plano — el punto pendiente de la revisión original ya estaba resuelto.

### Security Review ✅ (completo — 2026-07-06)

Auditoría completa de código (no solo diff) sobre las 11 apps de `backend/apps/`. Confirmado sin hallazgos: IDOR, mass assignment de precios/descuentos, escalada de privilegios, SQL injection, SSRF, config JWT, CORS, exposición de notas internas o datos soft-deleted.

Vulnerabilidades nuevas corregidas:

| Severidad | Hallazgo | Archivo | Fix |
|---|---|---|---|
| 🟠 Media | User enumeration en `/auth/register/` (mensaje distinto si el teléfono/email ya existe) | `authentication/serializers.py`, `authentication/services.py` | Se quitan validadores de unicidad del serializer (incluido el `UniqueValidator` implícito de DRF en campos `unique=True`); `RegisterService.register()` retorna la cuenta existente sin error si el teléfono ya existe, y registra sin email si el email ya pertenece a otra cuenta. La vista siempre responde 201 |
| 🟠 Media | Sin rate limiting en `/auth/register/` ni `/quotes/estimate/` (endpoint público que procesa STL — CPU-bound) | `authentication/views.py`, `quotes/views.py` | `RegisterThrottle` (10/h) y `QuoteEstimateThrottle` (20/h) en `core/throttles.py` |
| 🟡 Media/Alta (según despliegue) | Archivos subidos (comprobantes de pago, STL) solo tenían control de acceso a nivel de API — si se servían como estáticos vía nginx quedarían públicos sin auth | `core/media_access.py`, `core/media_views.py`, `orders/serializers.py`, `payments/serializers.py` | `RequestFileSerializer.file_url` y `PaymentSerializer.proof_file_url` ahora emiten un enlace de descarga firmado (`django.core.signing`, TTL 10 min) en vez de la ruta cruda de `/media/`. La vista `ProtectedMediaDownloadView` (`/api/v1/media/download/<token>/`) valida el token y responde con `X-Accel-Redirect` en producción (nginx sirve el archivo real desde un `location internal`) o el archivo directo en DEBUG. Nginx nunca expone `/media/` públicamente — ver `docs/deployment/10-vps-setup-guide.md` |

CI/CD: se agregó el job `security` a `.github/workflows/ci.yml` (pip-audit, npm audit, gitleaks) como parte obligatoria del `ci-gate` que condiciona el deploy — ver `docs/deployment/09-deployment.md`.

Sin pendientes — los 3 hallazgos de esta revisión quedaron corregidos.

### Mano de obra itemizada ✅ (completo — 2026-07-08)

Se reemplazó `labor_cost = print_time_hours × labor_cost_per_hour` por un modelo de
mano de obra manual itemizada. Motivo: esa fórmula cobraba por tiempo de máquina
(ya cubierto por `energy_cost`), no por el tiempo humano real de preparar, quitar
soportes, empacar o atender al cliente.

- `LaborTaskType` (app `configuration`, catálogo editable por admin: Post-procesado,
  Empaque, Soporte al cliente por defecto) + `QuoteLaborEntry` (app `quotes`, línea
  de mano de obra por cotización: trabajador + categoría + minutos, costo congelado
  al crear con `on_delete=SET_NULL` en `task_type` para no romper historial).
- `QuoteCalculatorService.calculate()` y `QuoteService.create_quote()` aceptan
  `labor_entries: list[dict]`; `print_time_hours` ya solo alimenta `energy_cost`.
  Sin `labor_entries`, `labor_cost = 0.00` (aplica al cotizador público).
- Endpoints nuevos: `/api/v1/admin/labor-task-types/` (CRUD). `labor_entries` es un
  campo opcional nuevo en `POST /api/v1/admin/calculator/calculate/` y
  `POST /api/v1/admin/orders/{order_id}/quote/`.
- Frontend: tarjeta "Cotizar" rediseñada (tarifa por hora, minutos por categoría,
  trabajadores extra) + `AdminLaborTaskTypesView` para administrar el catálogo.
- Fórmula oficial actualizada en `docs/business/05-cost-calculator.md`.
- Fuera de alcance deliberado: el PDF de cotización sigue mostrando un solo renglón
  agregado de "Mano de obra" (no itemizado); el desglose por trabajador/tarea es
  una herramienta interna de captura, no algo que vea el cliente.

### Margen editable por cotización + tooltips explicativos ✅ (completo — 2026-07-10)

- `QuoteCalculatorService.calculate()` y `QuoteService.create_quote()` aceptan
  `profit_margin_percentage` opcional — si se envía, reemplaza el default de
  `BusinessConfig` solo para esa cotización (mismo patrón que `labor_entries`).
  Sin override, se comporta igual que antes. Rango `0.00`–`999.99`, sin piso ni
  techo de negocio impuesto. El margen efectivo (override o default) se guarda en
  `quote_snapshots.profit_margin_percentage` — el snapshot siempre refleja lo que
  realmente se cobró.
- Se corrigió un bug de etiqueta: "Subtotal + margen" en el formulario de cotizar
  (admin) en realidad mostraba el subtotal *antes* del margen. Ahora son dos
  renglones reales: "Subtotal" y "Margen de ganancia" (monto exacto). Solo visible
  en el panel admin — el cliente sigue viendo el desglose sin esa línea.
- Componente `InfoTooltip.vue` (ícono "i" circular SVG, mismo estilo que los íconos
  del sidebar — no emoji) reutilizado en los 5 campos del formulario y las 8 líneas
  del desglose de "Crear cotización", explicando de qué trata cada costo y
  aclarando la diferencia entre `post_processing_cost` (materiales de acabado) y
  la categoría de mano de obra "Post-procesado" (tiempo de aplicarlos).
- El catálogo de categorías de mano de obra (`LaborTaskType`) ya permite agregar
  categorías más granulares (Lijado, Pintura, Ensamblaje, etc.) sin tocar código —
  sustituye la necesidad de itemizar "post-procesado" en el cálculo mismo.

### PDF de cotización: bugs de maquetado + copia diferenciada admin/cliente ✅ (completo — 2026-07-10)

`backend/apps/quotes/pdf_service.py` — `QuotePDFService.generate()` ahora recibe
`viewer_is_admin: bool`. La vista (`QuotePDFView`) lo calcula de
`request.user.is_admin`; el mismo endpoint (`GET /api/v1/quotes/{id}/pdf/`) sirve
dos copias distintas según quién lo descargue.

- Bugs de maquetado corregidos: el título ("Tonko", 22pt) se traslapaba
  con el subtítulo porque heredaba `leading=12` del estilo "Normal" (pensado para
  10pt) — se le dio `leading` propio. El separador del pie (`"─" * 80`) usaba un
  carácter Unicode que Helvetica no tiene y se veía como bloques rotos — se
  reemplazó por un `HRFlowable` (línea vectorial real). El documento se
  desbordaba a una segunda página casi vacía solo por el pie — se ajustaron
  márgenes/espaciados para que quepa en una página.
- Copia cliente: ya no ve ningún desglose de costos internos (ni siquiera
  Material/Energía/Mano de obra, que sí itemiza el portal web) ni la Ganancia —
  solo Subtotal → Descuento (si aplica) → IVA → Total, como cualquier factura.
  Copia admin: conserva el desglose completo de costeo para uso interno.
- Los `TextChoices` que antes se imprimían en inglés tal cual llegaban del modelo
  (`REFERENCE`, `PRINTABLE_FILE`, `NORMAL`, `URGENT`, `PICKUP`, `SHIPPING`,
  `PENDING`/`ACCEPTED`/`REJECTED`/`EXPIRED`) ahora se traducen con diccionarios
  que replican las mismas etiquetas de `frontend/src/utils/formatters.ts`
  (el backend no puede importar ese archivo TS).
- Se quitó la mención a "recolección en taller" en la nota de métodos de pago —
  el negocio no opera desde un local físico.
- Barrido completo de la etiqueta `DeliveryMethod.PICKUP`: aparecía como
  "Recoger en taller" (`i18n/locales/es.ts`, `OrderCreateView.vue`,
  `AdminOrderCreateView.vue`) o "Recoger en tienda" (`formatters.ts`,
  `pdf_service.py`) en distintos puntos de la app — ninguno de los dos es
  correcto, es un negocio operado desde casa sin local público. Unificado a
  "Recolección personal" en los 5 archivos. También se corrigió la FAQ
  sembrada "¿Hacen envíos?" (`seed_faqs.py`, aún sin datos en BD), que invitaba
  al cliente a pasar "directamente en nuestro taller en Tuxtla Gutiérrez,
  Chiapas" — ahora dice que el día y punto de encuentro se coordinan después
  de aceptar la cotización, sin implicar un local físico.
- Nombre del negocio corregido a "Tonko" (no "Tonko") en
  todos los puntos donde el cliente/admin lo ve tal cual: encabezado y pie del
  PDF, `<title>` del navegador (`frontend/index.html`), nombre de instalación
  PWA (`frontend/public/manifest.json`), remitente de correos
  (`DEFAULT_FROM_EMAIL` en `backend/config/settings.py`) y el aviso de
  licencias en `OrderCreateView.vue`. El sidebar y la pantalla de login ya se
  veían en mayúsculas por CSS (`uppercase`), no requirieron cambio. Subtítulo
  del PDF simplificado a solo la ubicación ("Tuxtla Gutiérrez, Chiapas"), sin
  el eslogan "Impresión 3D Personalizada".
- Encabezados de sección del PDF pasados de Title Case a frase normal (solo la
  primera letra en mayúscula): "Información del pedido", "Desglose de
  costos"/"Total de tu cotización", "Opciones de pago".

### Campos numéricos editables sin decimales forzados ✅ (completo — 2026-07-10)

El backend serializa los `DecimalField` con sus decimales fijos (`330.00`,
`2.50`, `10.00`) porque así preservan precisión para cálculos financieros —
correcto para el modelo, pero confuso como valor inicial de un `<input
type="number">` editable: el usuario ve ceros que no escribió. Nueva utilidad
`trimDecimal()` en `frontend/src/utils/formatters.ts` (parsea a `Number` y
regresa `String(num)`, lo que elimina los ceros de más sin tocar la precisión
real) aplicada en todos los puntos donde un formulario se precarga con un
Decimal existente del backend: `AdminConfigView.vue` (los 11 campos de
costos/márgenes/multiplicadores/IVA, al cargar y al guardar),
`AdminOrderDetailView.vue` (precarga de tarifa de mano de obra y margen desde
`BusinessConfig` al abrir un pedido), `AdminMaterialsView.vue` (precio por kg
al editar un material) y `AdminDiscountsView.vue` (valor del descuento y
monto mínimo al editar un cupón). Verificado en vivo con Playwright: los
campos muestran "330" en vez de "330.00" y se mantienen así después de
guardar (no revierten al recargar).

### Scheduler ✅ (completo — 2026-06-14)

`backend/scheduler.py` + `backend/apps/orders/jobs.py`

- Job `cancel_expired_deposits`: corre cada hora, cancela pedidos en `PENDING_DEPOSIT`
  que superaron `BusinessConfig.deposit_deadline_hours` (default 72h)
- Job `send_deposit_reminders`: corre cada 6 horas, envía recordatorio de pago 24h antes
  del vencimiento del plazo de anticipo. Usa EventType `DEPOSIT_REMINDER` para deduplicar
- Usa subquery sobre `ProductionHistory` para calcular desde cuándo el pedido está en ese estado
- `ProductionHistory.changed_by` ahora es nullable — `NULL` = acción automática del sistema
- En dev: arrancar con `runserver` (el scheduler se inicia en el proceso hijo, `RUN_MAIN=true`)
- En producción: `SCHEDULER_AUTOSTART=true` en el entorno de gunicorn

### Auditoría de calidad ✅ (completo — 2026-07-03)

Bugs corregidos y mejoras aplicadas:

| Severidad | Hallazgo | Fix |
|---|---|---|
| 🔴 Crítico | FULL_PAYMENT siempre transitaba a PENDING_DEPOSIT | `quotes/services.py`: condicional FULLY_PAID vs PENDING_DEPOSIT |
| 🔴 Crítico | ValidateDiscountCodeView ignoraba min_order_amount | `loyalty/serializers.py`: campo `order_total` requerido |
| 🟠 Media | OrderReviewView solo aceptaba GET (POST daba 405) | `reviews/views.py`: unificar GET+POST en un endpoint |
| 🟠 Media | `success_response(data=None)` omitía clave `data` | `core/responses.py`: siempre incluir `data` en payload |
| 🟡 Baja | `except Exception` en snapshot de cotización | `quotes/views.py`: `except ObjectDoesNotExist` |
| 🟡 Baja | `min_value=0` en DecimalField causaba warning DRF | `loyalty/serializers.py`: `min_value=Decimal("0")` |
| 🟡 Baja | PWA sin íconos — no instalable | `frontend/public/icons/icon-192.png` y `icon-512.png` |
| 🟡 Baja | SW sin SPA fallback offline | `frontend/public/sw.js`: cachear index.html + `navigate` fallback |
| 🟡 Baja | HelloWorld.vue sin uso | Eliminado |
| 🟡 Baja | Tipos `any[]` en vistas de archivos | Interfaz `OrderFile` en `types/index.ts` |
| 🟡 Baja | Acciones destructivas sin confirmación (frontend) | `confirm()` en eliminar cupones y festivos |

Tests nuevos: loyalty (33), reviews (24), materials (30) — total 678 pasando ✅

### Auditoría completa (backend + frontend + seguridad/despliegue) ✅ (completo — 2026-07-11)

Revisión de punta a punta de las 11 apps de backend, todo `frontend/src/modules` y
`components/ui`, y la configuración de despliegue — 51 hallazgos, los 51 resueltos.
No fue solo diagnóstico: cada hallazgo se corrigió y se probó (740 tests, antes 719).

**Bloqueadores de lanzamiento (los 7 más críticos):**
- El envío de OTP en producción nunca llamaba al `WhatsAppService` real (se quedaba
  en un `TODO`) — `authentication/services.py`: `_send()` ahora sí lo llama. Nadie
  podía iniciar sesión en producción hasta este fix.
- Path traversal en la descarga firmada de archivos (`core/media_access.py`,
  `core/media_views.py`): un `file_url` con `../../../.env` disfrazado de archivo
  propio podía filtrar el `.env` del servidor. Se valida host + se normaliza la
  ruta y se rechaza cualquier intento de escapar de `MEDIA_ROOT`, con doble capa
  (al firmar el enlace y al servirlo).
- `select_for_update()` (antes cero en todo el repo) en `payments/services.py`
  (confirmar pago, rechazar, pago manual, reembolso), `production/services.py`
  (transición de estado, cancelar, revertir) y `quotes/services.py` (aceptar
  cotización) — dos acciones simultáneas sobre el mismo pago/pedido ya no pueden
  duplicarse ni corromper el estado.
- Un pedido podía pasar a `PRINTING` sin que el pago estuviera confirmado
  (`production/services.py`: nueva validación de `payment_status` antes de esa
  transición, antes solo se exigía para `DELIVERED`).
- El botón "Desactivar" de un cupón (`AdminDiscountsView.vue`) en realidad lo
  borraba permanentemente tras un `confirm()` nativo que sí avisaba "no se puede
  deshacer" — la etiqueta mentía. Ahora usa el mismo modal de confirmación que el
  resto de la app, con copia que explica que es reversible desde "Editar". Mismo
  fix aplicado al borrado de días festivos en `AdminConfigView.vue`.
- Los archivos subidos (comprobantes, STL) se guardan en `backend/media/` del VPS
  sin respaldo — la documentación decía "Cloudinary" pero nunca se conectó
  (`CLOUDINARY_STORAGE` en `settings.py` es configuración muerta). Se corrigió
  `docs/deployment/09-deployment.md` para reflejar la realidad y el script de
  backup del Paso 13 (`docs/deployment/10-vps-setup-guide.md`) ahora también
  respalda `backend/media/`, no solo la base de datos.
- Django actualizado de 5.1.4 (fuera de soporte de seguridad desde dic. 2025) a
  5.2.16 LTS (soporte hasta 2028).

**Backend — resto de hallazgos:**
- `confirm_payment`/`create_manual_confirmation` ahora avanzan `order.status` a
  `FULLY_PAID` automáticamente cuando el pago confirmado deja el pedido pagado
  del todo (antes había que hacerlo a mano en un segundo paso).
- Subida de archivos de pedido movida de `open()/write()` a mano en `views.py` a
  `default_storage` (portable a otro backend de almacenamiento); auto-cotización
  movida a `OrderService.try_auto_quote()` — ya no vive en `views.py` ni traga
  excepciones inesperadas (solo `ValueError` de un STL inválido, todo lo demás se
  propaga).
- `DiscountService.apply_discount()` documentado como no conectado a ningún flujo
  real de checkout (decisión de producto pendiente, no algo para inventar aquí) y
  con bloqueo de fila agregado para cuando sí se conecte.
- Límite de triángulos del cotizador STL público bajado a 150,000 (antes 2M) y
  tamaño máximo de archivo a 8MB — el parseo es un bucle puro de Python, un
  archivo grande tiene costo real de CPU por petición sin autenticar.
- Ingresos del dashboard (`monthly_revenue`, `revenue_by_month`) ahora filtran
  `is_deleted=False`, igual que el resto de las métricas de la misma vista.
- `IsOwnerOrAdmin`/`is_owner_or_admin()` (antes sin usar) reemplaza 16 copias a
  mano de `if obj.customer_id != request.user.id and not request.user.is_admin`
  repartidas en orders/payments/production/quotes/reviews/shipping.
- Tests nuevos para `remind_pending_deposits` (antes sin ninguno): límite de 24h,
  deduplicación, plazo configurable.
- `CheckConstraint` de `amount > 0` en `Payment` a nivel de base de datos (antes
  solo en los serializers).
- Notificaciones (`NotificationService.notify_*`) movidas a
  `transaction.on_commit()` en los 4 services.py que las disparan — antes una
  llamada HTTP a WhatsApp/SMTP lenta o caída mantenía abierta la transacción de
  base de datos.
- `CreateReviewView` (alias sin uso, sin referencia en ningún `urls.py`) eliminado.

**Seguridad/despliegue:**
- Endpoint `GET /api/v1/health/` (sin autenticar, consulta barata a la BD) para
  monitoreo — antes la guía de VPS apuntaba UptimeRobot al dashboard de admin,
  que requiere sesión y siempre respondía 401.
- `CSRF_TRUSTED_ORIGINS` agregado a `.env.example` (el código ya la leía, la guía
  de VPS ya la mencionaba, pero el archivo de ejemplo no — quien lo copiara tal
  cual se quedaba con el default de desarrollo en producción).

**Frontend — UX y accesibilidad:**
- Contraste de texto de error corregido (`AppInput.vue`, `StlViewer.vue`):
  `text-red-600` sobre `bg-surface` daba ~2.5:1, muy debajo del mínimo WCAG AA —
  ahora `text-red-400`, igual que el resto de la app.
- Sidebar (`AppLayout.vue`) sin ningún manejo para móvil — ahora es un cajón
  (`fixed` + `translate-x`) con botón de hamburguesa, overlay, y se cierra solo
  al navegar. En escritorio (`md:` en adelante) se comporta igual que antes.
- `material_type` crudo (`RESIN`, `OTHER`) ya no se filtra a la lista de
  materiales — usa el mismo mapeo de etiquetas que ya existía en el formulario.
- ~11 botones/enlaces con `hover:bg-brand`/`hover:text-brand` idéntico al estado
  normal (sin feedback visual al pasar el mouse) corregidos a `/90`/`/80`.
- Accesibilidad: `role="dialog"`/`aria-modal` en los modales que no lo tenían
  (Materiales, Descuentos); `aria-label` en botones de solo ícono (quitar
  archivo/trabajador) y en las 5 estrellas de reseña (`aria-pressed` también);
  `aria-expanded`/`aria-controls` en el acordeón de FAQ; `<label>` (visualmente
  oculto con `sr-only`) en las cajas de notas internas y comentario de reseña.
  Además, dos botones "Editar" con texto naranja pequeño directo sobre
  `bg-surface` (3.48:1, bajo el mínimo para texto normal según la regla de
  contraste de `visual-identity.md`) pasaron al estilo neutro ya usado en otras
  vistas de catálogo.
- `AdminOrderDetailView.vue` no tenía el estado "pedido no encontrado" que sí
  tiene la vista del cliente — mismo bloque agregado.
- Pulido menor: un tono de naranja no oficial (`bg-orange-400`) en el dashboard
  duplicaba el acento de marca en la misma cuadrícula de KPIs → `bg-pink-400`;
  el campo "Descripción" del formulario de pedido se llamaba "Comentarios" solo
  en la versión admin (mismo campo, dos nombres) → unificado. La diferencia real
  de que sea opcional en el formulario admin y obligatorio en el del cliente sí
  se dejó intacta — es una distinción real del backend (`AdminOrderCreateSerializer`
  vs `OrderCreateSerializer`), no un descuido.
- Dos hallazgos extra encontrados usando la app en vivo (no los agarra un análisis
  de código): el total en "Historial de estados" venía pegado dentro de una
  oración de texto gris plano junto con el UUID completo de la cotización — el
  ID se acortó al mismo formato de 8 caracteres que ya usa el resto de la app
  (`quotes/services.py`), y el monto ahora tiene su propio tratamiento
  tipográfico (blanco, negrita) vía `parseHistoryNote()` en
  `utils/formatters.ts`, usado en ambas vistas (cliente y admin). Y el mismo
  bug de validación inline que ya se había corregido para el admin apareció
  también en "Crear pedido" del cliente (`OrderCreateView.vue`) — el error de
  descripción vacía salía en la alerta genérica en vez de junto al campo.

### Dependencias actualizadas + Sentry listo para activar ✅ (completo — 2026-07-11)

- `pip-audit`/`npm audit` corrieron limpio después de actualizar
  `djangorestframework-simplejwt` (5.3.1 → 5.5.1, PYSEC-2026-1305) y
  `python-dotenv` (1.0.1 → 1.2.2, CVE-2026-28684) — ambas tenían vulnerabilidades
  conocidas con parche disponible. 740 tests siguen pasando después del upgrade.
- Sentry (`sentry-sdk` agregado a `requirements.txt`) queda con el cableado
  listo en `config/settings.py` pero **inactivo por diseño**: sin `SENTRY_DSN`
  en el `.env`, el bloque completo se salta y no cambia nada del comportamiento
  actual — no hace falta tener cuenta de Sentry para que el proyecto funcione.
  En cuanto se agregue el DSN (cuenta gratuita en sentry.io, proyecto tipo
  "Django"), cualquier error 500 en producción se reporta automáticamente, sin
  tocar código de nuevo. Sin tracing de performance (`traces_sample_rate=0.0`)
  para no gastar la cuota gratuita — solo errores.
- Límite de intentos compartido entre workers de gunicorn — resuelto el
  2026-07-16 sin Redis, ver sección siguiente.

### Disponibilidad de color por material (sin gramos por color) ✅ (completo — 2026-07-12)

El catálogo de materiales solo guardaba un total de gramos por *material*
(ej. "PLA eSUN"), no por color — no había forma de saber "cuánto negro
tengo" vs "cuánto blanco". Se descartó llevar gramaje por color (decisión
explícita del usuario: "no usar gramos") a favor de un simple disponible/
agotado por color, que es lo que realmente se necesitaba ("saber qué
colores, qué material tengo disponible").

- `Material.available_colors` cambió de `list[str]` a
  `list[{"name": str, "in_stock": bool}]` — migración de datos
  (`materials/migrations/0002_available_colors_in_stock.py`) convierte los
  colores existentes a `in_stock=True` (no había forma de saber su estado
  real antes de este cambio). Sin cambio de esquema (sigue siendo un
  JSONField).
- Nuevo endpoint `PATCH /api/v1/admin/materials/{id}/colors/` (`{name,
  in_stock}`) — `MaterialService.set_color_stock()` marca un color como
  disponible o agotado sin tocar `stock_grams` ni el resto del material.
- Frontend (`AdminMaterialsView.vue`): los colores en la lista ahora son
  chips clicables — un clic alterna disponible (verde, patrón ya usado para
  "Activa") / agotado (gris, tachado), con actualización optimista y sin
  abrir ningún modal. El modal de "Editar" ya no tiene un campo de texto de
  colores separados por coma — administra qué colores existen (agregar/
  quitar nombre) con chips + un campo para agregar; los colores nuevos
  entran como disponibles por default.
- `stock_grams` (el total en gramos) se queda exactamente igual que antes —
  sigue siendo manual vía "Ajustar stock", sin relación con los colores.
  **Nota:** este punto quedó obsoleto un día después — ver la sección
  siguiente, donde se elimina `stock_grams` por completo.

### Materiales sin gramos — solo disponible/agotado ✅ (completo — 2026-07-13)

El formulario de "Nuevo material" seguía pidiendo "Stock actual (g)" y
"Stock mínimo (g)". El usuario rechazó ambos campos explícitamente ("no
quiero poner el stock actual en gramos, porque no sé ni cuanto tengo,
tampoco el stock mínimo") — la misma objeción que ya había llevado a quitar
el gramaje por color un día antes, ahora extendida al material completo. Se
eliminó el inventario en gramos de todo el módulo de materiales, no solo del
formulario.

- `Material` perdió `stock_grams`/`min_stock_grams` (`DecimalField`) y ganó
  `in_stock` (`BooleanField`, default `True`) —
  `materials/migrations/0003_replace_stock_grams_with_in_stock.py`.
- Se eliminó todo el flujo de ajuste cuantitativo: `MaterialService.add_stock()`
  / `deduct_stock()`, `StockAdjustmentSerializer`, `AdminStockAdjustmentView`
  (POST con `{operation, grams}`), el filtro `?low_stock=true` y
  `get_low_stock_materials()`. En su lugar, `AdminMaterialStockView` (PATCH
  `/api/v1/admin/materials/{id}/stock/`, `{in_stock: bool}`) marca el
  material completo como disponible/agotado con un solo booleano —
  `MaterialService.set_material_stock()`. El filtro de listado pasó a
  `?in_stock_only=true`.
- Frontend (`AdminMaterialsView.vue`): el modal de crear/editar ya no tiene
  ningún campo numérico de inventario, solo dos checkboxes ("Disponible",
  "Activo"). Se quitó el modal completo de "Ajustar stock" y el botón que lo
  abría. En la lista, el material tiene ahora su propio badge clicable
  ("Disponible"/"Agotado", verde/rojo) junto al nombre, con el mismo patrón
  de actualización optimista que ya tenían los chips de color. El filtro
  "Stock bajo" se reemplazó por "Solo disponibles".
- Con esto, el módulo de materiales queda 100% cualitativo: nunca pide una
  cantidad, solo "¿hay o no hay?" — a nivel de material y a nivel de color.
  El control de cantidad real lo sigue llevando el usuario de forma física.

### Revisión completa de la app: 13 de 13 hallazgos corregidos ✅ (completo — 2026-07-14)

Revisión de las 11 apps de backend y todas las vistas de frontend (4 agentes
en paralelo por área + verificación manual de los hallazgos más severos
leyendo el código fuente). 13 hallazgos totales (2 críticos, 1 alto, 7
medios, 3 bajos) — los 13 corregidos, con tests nuevos donde aplicó y
verificación en vivo de los cambios de mayor riesgo. 749 tests pasando
(antes 745), `manage.py check` y typecheck de frontend limpios.

- **Reseñas rotas al 100%** — `orderService.ts: createReview()` llamaba a
  `POST /orders/{id}/review/create/`, una ruta que nunca existió (la real es
  `/orders/{id}/review/`, GET+POST unificados desde la auditoría del
  2026-07-03). Ningún cliente podía calificar un pedido en producción. Fix
  de una línea, verificado en vivo con Playwright (flujo completo de
  calificar un pedido `DELIVERED`).
- **Cotización rechazada/vencida dejaba el pedido sin salida** — ni
  `reject_quote()` ni `expire_quote()` (`quotes/services.py`) tocaban
  `order.status`, y `VALID_TRANSITIONS[QUOTED]` (`production/services.py`)
  solo permitía `APPROVED`/`CANCELLED` — nunca de vuelta. Un pedido con
  cotización rechazada quedaba bloqueado para recibir una nueva cotización
  por el flujo normal (el admin solo tenía el atajo no documentado de
  "Revertir estado"). Este vacío también existía en la documentación
  oficial (`docs/appendices/status-flow.md` nunca definía el caso) — se
  confirmó la regla con el usuario antes de tocar código: **ambos métodos
  ahora regresan el pedido a `RECEIVED` automáticamente** vía
  `OrderStatusTransitionService`, con `QUOTED → RECEIVED` agregado a
  `VALID_TRANSITIONS` y a `status-flow.md`. Tests nuevos en
  `quotes/tests/test_services.py` (incluye uno que reproduce el bug original:
  rechazar y luego volver a cotizar con éxito). Verificado en vivo end to
  end vía API real (rechazar → `order.status == RECEIVED` → recotizar sin
  error).
- **Refresh de JWT sin mutex podía desloguear sesiones válidas** —
  `frontend/src/services/api.ts`: el refresh token es de un solo uso
  (`ROTATE_REFRESH_TOKENS` + `BLACKLIST_AFTER_ROTATION`), pero cada petición
  fallida con 401 disparaba su propio refresh sin coordinación. Cualquier
  vista con varias llamadas paralelas (ej. `OrderDetailView.reload()`, un
  `Promise.all` de 5 peticiones) con el access token vencido provocaba 5
  refresh casi simultáneos con el mismo refresh token — solo el primero
  tenía éxito, los otros 4 llegaban con el token ya rotado y forzaban un
  logout de una sesión en realidad válida. Fix: una sola promesa de refresh
  compartida entre peticiones concurrentes (`refreshAccessToken()`).
  Verificado en vivo con Playwright inyectando un access token inválido y
  contando las llamadas reales a `/auth/token/refresh/` (antes: 5,
  después: 1 — sin logout espontáneo).
- **`task_type_id` de mano de obra sin validar** (medio) —
  `quotes/services.py`: un id borrado/inválido llegaba hasta el constraint
  de la base de datos como `IntegrityError` (500) en vez de un 400 limpio.
  Se agregó validación explícita contra `LaborTaskType` antes del
  `bulk_create`, dentro de la misma transacción — ahora es un `ValueError`
  capturado por la vista. Test nuevo + verificado en vivo vía API real.
- **Fecha vacía trababa el guardado de un cupón** (medio) —
  `AdminDiscountsView.vue`: `valid_from` no tenía el guard que sí tenía
  `valid_until`; un `datetime-local` vacío lanzaba `RangeError` antes del
  `try`, dejando el botón "Crear" con el spinner girando para siempre sin
  mensaje. Verificado en vivo con Playwright.
- **Límite de archivo desincronizado 20MB/8MB** (medio) — el cotizador
  público (`PublicQuoteView.vue`) seguía anunciando y validando 20 MB
  después de que el backend bajó el límite real a 8 MB (auditoría del
  2026-07-11). Frontend actualizado a 8 MB.
- **Mensajes de error genéricos en inglés en el admin** (medio) — el
  exception handler global siempre responde `message: "Validation error"`;
  el detalle real por campo vive en `errors`, que casi ningún catch del
  admin leía. Nuevo helper compartido `frontend/src/utils/errors.ts`
  (`extractErrorMessage()`) — muestra `{campo}: {detalle}` real del backend
  en vez del genérico, con fallback correcto cuando no hay `errors` por
  campo (ej. mensajes de negocio ya específicos como "Ya existe un código
  con ese nombre"). Wireado en las 26 llamadas afectadas de 8 vistas admin.
  Verificado en vivo.
- **Pedido huérfano si fallaba la subida de archivo** (medio) —
  `OrderCreateView.vue`/`AdminOrderCreateView.vue`: el pedido ya existía en
  el backend si `addWebModelLink`/`uploadOrderFile` fallaba después de
  `createOrder()`, pero el usuario se quedaba en el formulario con un error
  genérico que invitaba a reintentar y duplicar el pedido. Ahora se separa
  la creación (crítica) de la subida (recuperable): si falla, un toast
  explica que el pedido sí se creó y navega al detalle, donde se puede
  volver a subir el archivo.
- **Sin validar negativos en mano de obra/envío/margen al cotizar** (medio)
  — `AdminOrderDetailView.vue`: `validateQuoteForm()` solo cubría peso y
  tiempo de impresión. Ahora también valida envío, tarifa por hora, margen,
  minutos por categoría y trabajadores extra.
- **Recordatorio de anticipo duplicable entre workers de gunicorn** (medio)
  — cada worker corre su propio `BackgroundScheduler` sin coordinación;
  el chequeo de "ya avisado" no evitaba la carrera. `UniqueConstraint`
  condicional nueva en `OrderEvent` (order + event_type, solo para
  `DEPOSIT_REMINDER`) — el evento se reclama antes de notificar, y si el
  envío falla se borra el reclamo para reintentar en la siguiente corrida.
  Tests nuevos: constraint rechaza duplicados + reintento tras fallo.
- **`set_color_stock` sin validar forma del JSONField** (bajo) —
  `materials/services.py`: un elemento sin la clave `name` lanzaba
  `KeyError` sin capturar. Ahora se salta de forma segura.
- **Fuga de `ResizeObserver` en el visor STL** (bajo) — `StlViewer.vue`:
  cada cambio de `props.url` dejaba un observer colgado sin desconectar. Se
  encontró en el camino un segundo leak relacionado no reportado
  originalmente: el loop de `requestAnimationFrame` viejo tampoco se
  cancelaba, y terminaba renderizando su escena vieja sobre el renderer
  nuevo (variable compartida `renderer`). Ambos corregidos juntos.
- **Falla parcial silenciosa en detalle de pedido admin** (bajo) —
  `AdminOrderDetailView.vue`: un solo `Promise.all` mezclaba la carga del
  pedido (crítica) con impresoras/mano de obra/config (secundario); si solo
  esto último fallaba, se tapaba una página que en realidad sí había
  cargado con "Error al cargar el pedido". Separado en dos bloques —
  la carga del pedido bloquea la página si falla, el resto solo muestra un
  toast específico.

Reporte completo con antes/después de cada hallazgo:
https://claude.ai/code/artifact/bebd5a64-155c-4289-86b3-36fbaf390351

### Tiempo de impresión capturado en días/horas/minutos ✅ (completo — 2026-07-15)

El campo "Tiempo de impresión (horas)" de la tarjeta "Crear cotización"
(admin) pedía un decimal a mano (ej. "26.5") cuando Bambu Studio reporta el
tiempo en días/horas/minutos — obligaba a convertir a mano cada vez. Cambio
de UI únicamente, sin tocar el backend ni la fórmula: `print_time_hours`
sigue siendo el mismo campo `Decimal` que alimenta `energy_cost` (ver
`docs/business/05-cost-calculator.md`), solo cambió cómo se captura.

- `AdminOrderDetailView.vue`: el input único se reemplazó por tres campos
  (días / horas / min) bajo una sola etiqueta "Tiempo de impresión", con un
  computed (`printTimeHours`) que arma el decimal (`días×24 + horas +
  min/60`) antes de calcular o crear la cotización — el backend nunca se
  entera del cambio, sigue recibiendo el mismo string decimal de siempre.
  Validación de negativos y de "tiempo total > 0" movida a los tres
  sub-campos, con un solo mensaje de error para el grupo.
- Verificado en vivo: 1 día + 2 horas + 30 min → 26.5h → cotización
  calculada con éxito, y confirmado por API directa que el costo de energía
  resultante ($5.96 con una impresora de 180W) coincide exactamente con el
  cálculo esperado a mano.

### Rate limiting compartido entre workers de gunicorn, sin Redis ✅ (completo — 2026-07-16)

Decisión de negocio: el proyecto se trata como **de cara al público**, no
personal — cualquiera puede registrarse (`POST /auth/register/`) y el
cotizador exprés (`/cotizar`) es público sin cuenta, así que la superficie de
ataque es la de cualquier sitio abierto en internet, sin importar qué tan
chico sea el negocio real detrás. Con esa decisión, el único hallazgo
pendiente de la auditoría de seguridad (límite de intentos de OTP/registro/
cotizador roto entre los 3 workers de Gunicorn — cada uno llevaba su propio
contador en memoria, saltable rotando de worker) pasó de "aceptable para uso
personal" a "hay que arreglarlo".

- Se descartó Redis a propósito — la guía de despliegue ya lo marca como
  mejora de "Etapa 3" (cuando el negocio crezca), agregarlo solo para esto
  sería una pieza de infraestructura nueva para un problema que Django ya
  resuelve con lo que hay: `CACHES` en `config/settings.py` ahora usa
  `django.core.cache.backends.db.DatabaseCache` sobre la misma base de datos
  (Postgres en producción, SQLite en dev) — sin servicio nuevo que instalar,
  mantener ni asegurar.
- Requiere `python manage.py createcachetable` una sola vez (no es una
  migración normal) — agregado como paso en `docs/deployment/09-deployment.md`
  y `docs/deployment/10-vps-setup-guide.md`, junto a `migrate`.
- Verificado que el conteo persiste entre workers reales: se simuló con dos
  procesos de Python completamente independientes (no threads del mismo
  proceso) — el segundo proceso leyó correctamente las 3 solicitudes que
  había registrado el primero. Con el `LocMemCache` de antes, el segundo
  proceso habría visto 0. 749 tests siguen pasando sin cambios.

### Primer ciclo de QA con `/qa`: 4 hallazgos, los 4 corregidos ✅ (completo — 2026-07-17)

Primera corrida del skill `/qa` (nuevo, `.claude/commands/qa.md` — simula un
ciclo de QA real: no solo `pytest`, sino los 3 flujos completos en el
navegador vía Playwright con datos reales, más casos borde). Cubrió cliente
(registro, los 3 tipos de pedido, aceptar/rechazar cotización, pago, reseña,
repetir pedido), admin (cotizar con mano de obra itemizada, confirmar pago,
transiciones de estado completas hasta entregado) y el cotizador público.

- **🔴 "Repetir pedido" mostraba el pedido viejo bajo la URL del nuevo** —
  `OrderDetailView.vue`: `handleRepeat()` navega con `router.push` a
  `/orders/{id-nuevo}`, pero como es la misma ruta/componente que
  `/orders/{id-viejo}`, Vue Router reutiliza la instancia sin remontarla. El
  `orderId` se leía una sola vez con `const orderId = String(route.params.id)`
  al montar — nunca se refrescaba. Un cliente que repetía un pedido
  `DELIVERED` veía la review, el historial y el estado "Entregado" del
  pedido anterior en la pantalla del pedido nuevo (en realidad `RECIBIDO`,
  sin cotización). `orderId` pasó a `computed()` + `watch(() =>
  route.params.id, ...)` que vuelve a cargar todo cuando cambia. Verificado
  en vivo: pedido nuevo ahora muestra "Pendiente de análisis", sin archivos
  ni cotización heredados.
- **🟠 Doble clic duplicaba el pedido** — `OrderCreateView.vue` y
  `AdminOrderCreateView.vue`: el botón "Crear pedido" desactiva su `input`
  vía `:disabled="loading"`, pero esa actualización del DOM no alcanza a
  pintarse entre dos clics muy seguidos (confirmado con un doble clic
  programático: creó 2 pedidos idénticos). Se agregó `if (loading.value)
  return` como primera línea de `handleCreate()` en ambos archivos — el
  guard vive en el estado reactivo, no depende de que el navegador ya haya
  repintado. Mismo guard agregado en `handleCreateQuote()`
  (`AdminOrderDetailView.vue`) y `handleConfirm()` (`AdminPaymentsView.vue`)
  como prevención, aunque esos dos ya estaban protegidos del lado del
  backend. Verificado en vivo: el mismo doble clic programático que antes
  creaba 2 pedidos ahora crea solo 1.
- **🟡 Badges de estado duplicados en el detalle de pedido (admin)** —
  `AdminOrderDetailView.vue` muestra `order.status` y `order.payment_status`
  como dos badges separados en el encabezado; cuando ambos valen
  `FULLY_PAID` sus etiquetas son idénticas ("Pagado completo") y se veían
  repetidas una junto a la otra. El badge de pago ahora solo se muestra si
  su etiqueta es distinta a la del badge de estado.
- **🟡 Sin señal de que el comprobante de pago ya se envió** —
  `OrderDetailView.vue` (cliente): tras subir un comprobante, el botón
  "Subir comprobante" se quedaba exactamente igual — nada indicaba que el
  envío había funcionado más allá de un toast de 5 segundos. Ahora, si
  `pendingPayment.proof_file_url` ya existe, se muestra un aviso persistente
  ("Ya enviaste tu comprobante") y el botón cambia a "Subir otro
  comprobante".

De paso, se encontró y limpió un pedido con `status=''` (fuera del enum
`OrderStatus`) que hacía que `StatusBadge` mostrara un pill vacío en la
lista de pedidos — dato corrupto de una sesión de pruebas manual anterior,
no alcanzable por ningún flujo actual de la app (el modelo tiene
`default=RECEIVED` y `OrderStatusTransitionService` rechaza cualquier
`new_status` que no esté en `VALID_TRANSITIONS`).

749 tests de backend siguen pasando, typecheck de frontend limpio.

### Cotizador público descubrible + estimado sin STL ✅ (completo — 2026-07-18)

Dos cambios sobre el cotizador exprés público, a partir de retroalimentación
directa del usuario:

- **Ruta renombrada a inglés**: `/cotizar` → `/quote` (identificador de ruta,
  no copy de UI — la regla de "todo identificador en inglés" también aplica
  a rutas). El endpoint de backend ya estaba en inglés
  (`/api/v1/quotes/estimate/`), solo la ruta del frontend tenía el nombre en
  español.
- **Ahora es descubrible**: existía pero nada enlazaba a ella — quien
  abriera la app caía directo en el login sin enterarse de que podía cotizar
  sin cuenta. Se agregó "¿Solo quieres saber cuánto cuesta? Cotiza sin
  cuenta" en login y registro.
- **Estimado sin archivo STL**: no todos los clientes tienen el archivo a la
  mano. `PublicQuoteView.vue` ahora tiene dos modos con un selector arriba
  ("Subir archivo STL" / "No tengo el archivo") — el segundo pide peso
  (gramos) y tiempo de impresión (días/horas/min, mismo patrón que el
  formulario de cotizar del admin) y calcula con la misma fórmula, solo sin
  parsear un STL. Nuevo endpoint público `POST
  /api/v1/quotes/estimate/manual/` (`PublicManualEstimateView`,
  `AllowAny`, mismo throttle que el estimado por STL) — llama
  `QuoteCalculatorService.calculate()` directo con prioridad NORMAL, sin
  envío ni impresora, igual que el flujo de STL. Deliberadamente NO expone
  selección de impresora, mano de obra ni margen (eso es para la cotización
  real que hace el admin, no para un estimado público). Tests nuevos +
  verificado en vivo: 250g + 12h30 → $17,750.61, con "Volumen: —" (no hay
  STL del que sacarlo, a diferencia del modo con archivo).

753 tests de backend, typecheck de frontend limpio.

**Corrección el mismo día:** el estimado manual incluía post-procesado sin
dar opción de quitarlo (`include_post_processing` nunca se pasaba, se
quedaba en el default `True` de `QuoteCalculatorService.calculate()`).
`PublicManualEstimateSerializer` y la vista ganaron `include_post_processing`
(checkbox, default activado) y `shipping_cost` (opcional, default 0) —
mismas dos opciones del formulario de cotizar del admin que sí tienen
sentido para un visitante anónimo. Impresora, mano de obra y margen de
ganancia se dejaron fuera a propósito (ver docstring de
`PublicManualEstimateSerializer`): impresora requeriría un endpoint público
nuevo solo para listar equipo, y mano de obra/margen son controles internos
de la cotización real que hace el admin, no algo que un desconocido deba
poder tocar. Tests nuevos (con/sin post-procesado, con envío) + verificado
en vivo. 756 tests de backend.

**Segunda corrección el mismo día:** a petición del usuario, se agregó
también el selector de impresora que se había dejado fuera. Nuevo endpoint
`GET /api/v1/quotes/printers/` (`PublicPrinterListView`, `AllowAny`, sin
throttle — es una lectura barata, no un endpoint que procese archivos)
devuelve solo impresoras activas con `PublicPrinterSerializer` (id, name,
brand, power_watts — nada interno como `max_power_watts`, `is_active` ni
timestamps). `PublicManualEstimateSerializer` ganó `printer_id` opcional;
si no existe o está inactiva, 400 en vez de fallar en la lógica de cálculo.
Frontend: el desplegable "Impresora (opcional)" solo aparece si hay
impresoras activas que listar, mismo patrón "Sin impresora (energía = $0)"
que ya usa el formulario del admin. Verificado en vivo: impresora de 180W ×
2h con tarifa CFE de $1.25/kWh dio $0.45 de energía, exacto. 762 tests de
backend.

**Tercera corrección el mismo día — el usuario aclaró el pedido original:**
no eran ajustes puntuales, quería que el cotizador sin cuenta tuviera el
**mismo formulario completo** que usa el admin para cotizar, sin ningún
valor precargado desde `BusinessConfig` (ni el margen configurado ni
"post-procesado activado por default" — antes eso sí se precargaba).
Cambios:

- `include_post_processing` cambió su default de `True` a `False` en
  `PublicManualEstimateSerializer` — antes se incluía sin que el visitante
  lo pidiera.
- `profit_margin_percentage` ahora es un campo opcional del estimado
  público — igual que en la cotización real, si se deja vacío usa el
  default de `BusinessConfig` para el cálculo pero **nunca se revela** ese
  valor en la respuesta (`profit_margin_percentage_used` se sigue
  descartando) — nada precargado también significa no exponer el margen
  real del negocio a quien no puso nada.
- `labor_entries` (mismo `LaborEntryInputSerializer` que ya usaba la
  cotización real) ahora es aceptado por el estimado público. A diferencia
  de `create_quote()`, no valida `task_type_id` contra la base — como esto
  nunca se persiste, un id que no existe simplemente no causa error.
- Nuevo endpoint `GET /api/v1/quotes/labor-task-types/`
  (`PublicLaborTaskTypeListView`, `AllowAny`) — catálogo de categorías
  activas (`PublicLaborTaskTypeSerializer`: solo id y name) para el mismo
  patrón de inputs por categoría que ya usa el admin.
- Frontend: `PublicQuoteView.vue` reescrito para replicar la tarjeta
  "Crear cotización" del admin casi línea por línea — mismos computeds
  (`toMinutes`, `laborOwnMinutes`/`laborOwnCost`, `validExtraWorkers`,
  `laborTotalCost`, `laborEntries`), mismo patrón de trabajadores extra
  dinámicos, mismo desglose completo (Material, Energía, Mano de obra,
  Post-procesado, Empaque, Riesgo, Envío, Subtotal, Margen de ganancia,
  IVA, Total) — antes el resultado público omitía Empaque, Riesgo,
  Subtotal y Margen de ganancia por completo.

Verificado en vivo con los 3 valores default del catálogo (Post-procesado,
Empaque, Soporte al cliente) + un trabajador extra + margen manual del
25%: el desglose en pantalla antes de calcular ($31.67 de mano de obra)
coincidió exacto con el resultado del backend, y el margen aplicado
($4,114.27 subtotal × 25% = $1,028.57) fue correcto. El modo de archivo
STL (sin tocar) se verificó de nuevo para confirmar que no hubo regresión.
769 tests de backend, typecheck de frontend limpio.

### Cotizador público rediseñado como calculadora de costos en vivo ✅ (completo — 2026-07-18)

El usuario mostró capturas de una calculadora de costos de terceros (tarjetas
con ícono + valor en vivo por línea, slider de margen, gráfica de
distribución, cantidad de piezas) y pidió que el cotizador exprés de Tonko
se pareciera a eso. Antes de tocar código se confirmó el alcance con
tres preguntas explícitas: (1) **reemplaza** el cotizador exprés actual, no
es un producto aparte; (2) los costos nuevos que trae la referencia
(depreciación de impresora, gastos fijos/pieza, costo de diseño, comisión de
plataforma de venta, "otros costos" libres) **no** se agregan a la fórmula
oficial (`docs/business/05-cost-calculator.md` no cambia, `QuoteCalculatorService`
tampoco) — quedan aislados en esta herramienta; (3) sin multi-moneda ni
nombre de negocio configurable — Tonko solo opera en MXN a su
propio nombre.

- `PublicQuoteView.vue` quedó completamente reescrito: en vez de un
  formulario que llama al backend para calcular, ahora es una calculadora
  100% del lado del cliente — cada tarjeta (Material, Diseño, Mano de obra,
  Electricidad, Depreciación de impresora, Alquiler y gastos fijos, Envío y
  empaque, Otros costos, Impuestos y plataforma, Precio final) recalcula en
  vivo con `computed()` de Vue conforme se escribe, sin round-trip al
  servidor. El único costo real que se reutiliza sin reinventar es "Mano de
  obra" (mismo patrón de categorías + trabajadores extra ya construido para
  el formulario anterior).
- Nada precargado, igual que la corrección anterior: todos los campos
  inician vacíos, el margen de ganancia (slider 0–300%) inicia en 0%, el
  toggle de post-procesado/diseño inicia apagado.
- El único dato nuevo que sí toca el backend es la consulta de tarifa CFE
  por código postal — ya existía para el admin
  (`ElectricityRateLookupView`), se expuso una copia pública de solo lectura
  (`PublicElectricityRateLookupView`, `GET /api/v1/quotes/electricity-rate-lookup/`,
  `AllowAny`) porque es un dato de consulta (tabla de zonas CFE), no una
  regla de negocio configurable — no viola la decisión de la pregunta (2).
  El resto de los catálogos públicos ya existentes (`/quotes/printers/`,
  `/quotes/labor-task-types/`) se reutilizan tal cual.
- La subida de STL (`POST /api/v1/quotes/estimate/`) se conservó pero
  cambió de rol: antes calculaba el precio completo en el backend con la
  fórmula oficial; ahora solo se usa para autocompletar peso/tiempo de
  impresión en la calculadora nueva — el precio siempre lo calcula el
  frontend con las reglas de esta herramienta, nunca con
  `QuoteCalculatorService`.
- El endpoint `POST /api/v1/quotes/estimate/manual/`
  (`PublicManualEstimateView`) quedó sin ningún caller en el frontend tras
  este cambio, pero se dejó intacto (con sus tests) — sigue siendo una API
  pública válida y documentada, no código muerto de un refactor a medias.
- Gráfica de "Distribución de Costos": SVG nativo (`<circle>` con
  `stroke-dasharray`/`stroke-dashoffset`), sin librería de charts nueva.
  "Descargar Cotización PDF": `window.print()` con un bloque
  `hidden print:block` (variante `print:` nativa de Tailwind) que muestra
  un resumen limpio solo al imprimir/guardar como PDF — sin librería de PDF
  nueva tampoco.
- Bug encontrado y corregido durante la verificación en vivo con Playwright:
  el input de "Nombre del costo" en la tarjeta "Otros Costos" colapsaba a
  un ancho casi nulo — combinar `class="flex-1"` con `:class="inputCls"`
  (que ya trae `w-full`) en un contenedor `flex` produce un conflicto de
  layout entre `flex-basis` y `width`. Se corrigió envolviendo el input en
  un `<div class="flex-1">` en vez de aplicar `flex-1` directo al input.
- Verificado en vivo: Material 100g × $300/carrete ÷ 1000g/carrete = $30.00,
  Electricidad 2h × 180W ÷ 1000 × $1.25/kWh = $0.45, Subtotal $30.45,
  margen 50% = $15.23 — coincide exacto. 772 tests de backend (sin cambios
  en los 769 previos, +3 nuevos para el endpoint CFE público), typecheck de
  frontend limpio.

### Tres correcciones a la calculadora: sin impresora seleccionable, PDF real, día/hora/min ✅ (completo — 2026-07-19)

- **Sin selector de impresora en "Electricidad"**: el visitante anónimo no
  sabe (ni le importa) qué impresoras tiene el negocio en su catálogo
  interno — la tarjeta ahora solo pide tiempo de impresión, tarifa y
  potencia de la impresora del propio usuario, sin ningún `<select>` ligado
  a `GET /quotes/printers/`. El endpoint público de impresoras se dejó
  intacto (podría servir a otra vista después), solo se dejó de consumir
  aquí.
- **Descarga de PDF real** (antes usaba `window.print()`, que el usuario
  reportó que no le funcionaba): nuevo endpoint público
  `POST /api/v1/quotes/estimate/pdf/` (`PublicEstimatePdfView`, `AllowAny`,
  throttled) que recibe los mismos números que la calculadora ya calculó
  (nunca los recalcula ni los persiste) y regresa un PDF real generado con
  ReportLab (`QuotePDFService.generate_public_estimate()`, reusa la paleta
  y tipografía del PDF de cotizaciones reales pero sin desglose de costos
  internos ni ganancia — solo lo que el visitante ya ve en pantalla). Texto
  libre de un visitante anónimo (nombre del proyecto, nombres de "otros
  costos") se escapa con `xml.sax.saxutils.escape()` antes de pasar por
  `Paragraph` — reportlab interpreta el contenido de un `Paragraph` como
  marcado tipo XML, así que un "<" o "&" sin escapar rompía la generación
  (encontrado y corregido durante las pruebas: `AttributeError: 'str'
  object has no attribute 'wrapOn'`). El frontend descarga el blob con el
  mismo patrón ya usado para el PDF de cotizaciones reales
  (`quoteService.ts: downloadQuotePDF()`) — `responseType: 'blob'` +
  `URL.createObjectURL` + `<a download>` sintético. Se quitó el bloque
  `hidden print:block` y las clases `print:hidden` que ya no se usan.
- **Tiempo de impresión en día/hora/minuto**: se había simplificado a un
  solo campo de horas decimales al replicar la referencia visual del
  usuario — quedó revertido al patrón día/horas/min ya establecido en el
  resto de la app (`printDays`/`printHrs`/`printMins` + `computed()` que
  arma el decimal), incluida la conversión inversa al autocompletar desde
  un STL subido.
- **Depreciación de impresora agregada a la fórmula oficial** (a petición
  explícita del usuario, confirmada antes de tocar código porque implicaba
  modificar cotizaciones reales de aquí en adelante — inicialmente esta
  línea de costo se había dejado aislada solo en la calculadora pública):
  - `Printer` ganó `purchase_cost` y `estimated_lifetime_hours` (ambos
    opcionales/nulos — una impresora sin estos dos datos capturados
    simplemente no aporta depreciación, `$0.00`, no bloquea la cotización).
  - `QuoteCalculatorService.calculate()` calcula
    `depreciation_cost = (purchase_cost / estimated_lifetime_hours) × print_time_hours`
    cuando la impresora seleccionada tiene ambos datos, y lo suma a
    `base_cost` — no participa en `risk_cost` (el riesgo es sobre material
    y energía desperdiciados en una impresión fallida, no sobre desgaste
    del equipo).
  - `Quote.depreciation_cost` y `QuoteSnapshot.printer_purchase_cost`/
    `printer_estimated_lifetime_hours` (histórico congelado, mismo patrón
    que `printer_power_watts`) — migraciones nuevas en `configuration` y
    `quotes`.
  - `AdminPrintersView.vue`: dos campos nuevos opcionales ("Costo de
    compra", "Vida útil estimada en horas") en el formulario de impresora,
    badge "Depreciación activa" en la lista cuando ambos están capturados.
  - `AdminOrderDetailView.vue`: línea "Depreciación" en el desglose de
    "Crear cotización" (mismo patrón condicional que Riesgo/Empaque —
    solo se muestra si es mayor a $0).
  - PDF real de cotizaciones (`pdf_service.py`, copia admin): nueva fila
    "Depreciación" en el desglose interno. La copia del cliente sigue sin
    mostrar ningún desglose de costos, como ya era el caso.
  - `docs/business/05-cost-calculator.md` y `docs/architecture/03-database-design.md`/
    `04-api-specification.md` actualizados con la fórmula y el esquema
    nuevos — es la fórmula oficial de ahora en adelante, no un experimento
    aislado.
  - Verificado end-to-end vía API real (no solo pytest): impresora de
    $10,000 con 2,000h de vida útil × 5h de impresión →
    `depreciation_cost: 25.00`, incluido correctamente en `base_cost`.
  - **Nota operativa**: las migraciones nuevas se generaron pero no se
    habían aplicado a la base de datos de desarrollo real (`manage.py
    migrate` corregido en esta misma sesión — el primer intento de
    verificación en vivo falló con `OperationalError` hasta aplicarlas). Si
    el servidor de desarrollo ya estaba corriendo desde antes de esta
    sesión, reiniciarlo no aplica migraciones solo — siempre correr
    `manage.py migrate` explícitamente después de una migración nueva.

782 tests de backend (antes 775), `manage.py check` limpio, typecheck de
frontend limpio.

### Íconos consistentes en toda la app — sin emoji decorativos ✅ (completo — 2026-07-20)

El sidebar ya tenía su propio lenguaje de íconos (SVG de línea, estilo
Heroicons outline, `stroke-width: 1.5`, `currentColor`) definido inline en
`AppLayout.vue`. El resto de la app — tarjetas de la calculadora pública,
KPIs del dashboard, estados vacíos, alertas/toasts, botones de acción —
usaba emoji sueltos (📦✏️⚡📉🏠🚚🧾💲📋💬🖨️✅💳💰🚫🔍🔗📎📄✓✕👥) que se veían
genéricos frente al resto de la identidad visual morado/naranja.

- Nuevo módulo compartido `frontend/src/components/ui/icons.ts` — ~30
  íconos SVG (mismo patrón `stroke`/`viewBox` que ya usaba el sidebar,
  factorizado en una función `makeIcon()` reutilizable). Sin librería de
  íconos nueva — mismos paths estilo Heroicons outline que el sidebar ya
  usaba a mano, solo centralizados.
- `AppLayout.vue` se refactorizó para importar del módulo compartido en vez
  de duplicar los 11 íconos que ya tenía definidos inline — mismo resultado
  visual, menos código repetido.
- `AppAlert.vue` y `AppToast.vue` (usados en toda la app): los glifos
  ✕/✓/⚠/ℹ pasaron a `IconXCircle`/`IconCheckCircle`/`IconExclamationTriangle`/
  `IconInformationCircle` — un solo cambio, impacto en cada alerta y toast
  de la aplicación.
- `PublicQuoteView.vue` (la calculadora pública, la más emoji-densa por ser
  la más reciente): las 9 tarjetas de costo ganaron íconos reales
  (paquete, lápiz, reloj, rayo, tendencia a la baja, casa, camión, más,
  documento) en vez de emoji planos — el componente `Card` interno pasó de
  aceptar `icon: string` a `icon: Component`.
- Estados vacíos (`AdminOrderListView`, `AdminUsersView`, `AdminPaymentsView`,
  `AdminDiscountsView`, `AdminMaterialsView`, `OrderListView`,
  `OrderDetailView`, `AdminOrderDetailView` — 8 vistas): el emoji grande
  centrado de "no hay nada aquí" pasó a un ícono de línea de 40px.
  `AdminDiscountsView` reutiliza `IconTag` (el mismo ícono que ya usa
  "Descuentos" en el sidebar) en vez de introducir un ícono de boleto
  distinto — mismo concepto, mismo ícono en los dos lugares donde aparece.
- Dashboard admin: las 8 tarjetas de KPI (`AdminDashboardView.vue`) pasaron
  de `icon: '📋'` (string) a `icon: IconClipboardList` (componente),
  renderizado con `<component :is="metric.icon">`.
- Botones de acción con emoji de prefijo (📄 PDF, ✓ Confirmar, ✕ Rechazar,
  👥 Agregar trabajador, 🔗/📎 enlace/adjunto) en `OrderDetailView.vue` y
  `AdminOrderDetailView.vue` también se actualizaron.
- Deliberadamente sin tocar: las calificaciones de estrellas (★, patrón
  universal de rating, no lee como emoji genérico) y los botones ✕ diminutos
  de quitar un archivo/color/chip (glifo funcional minúsculo, no un ícono
  decorativo — extender el barrido ahí era desproporcionado).
- Typecheck de frontend limpio, verificado visualmente en vivo (dashboard,
  pagos, descuentos, materiales, calculadora pública, estado "no
  encontrado", alerta de error) — sin errores de consola en ninguna vista.

### Fix: PDF de la calculadora pública fallaba con "No se pudo generar el PDF" ✅ (completo — 2026-07-20)

Reportado por el usuario en vivo. Reproducido con Python/`urllib` directo al
endpoint (no con `curl` — en esta shell, `curl -d` con tildes en el body
corrompe la codificación UTF-8 del JSON y da un falso positivo distinto,
un `ParseError` de DRF con el mismo mensaje genérico "Validation error" que
casi lleva a un diagnóstico equivocado).

- Causa real: `PublicQuoteView.vue: downloadPdf()` armaba el arreglo `lines`
  con los valores crudos de los `computed()` (ej. `materialCost.value`) sin
  redondear — un costo de material como `110.20g ÷ 1000 × $330` da
  `36.366...`, no `36.37`. `PublicEstimatePdfSerializer.lines[].amount` es
  un `DecimalField(decimal_places=2)`, que por diseño rechaza cualquier
  valor con más de 2 decimales (`"Asegúrese de que no haya más de 2
  decimales."`) — correcto para un campo de dinero, pero el frontend nunca
  redondeaba antes de enviarlo. Como casi ningún costo real cae en
  exactamente 2 decimales (son resultado de divisiones), esto fallaba para
  prácticamente cualquier cotización real, no un caso raro.
- Fix de una línea de más: `.map((line) => ({ ..., amount:
  line.amount.toFixed(2) }))` después de filtrar los renglones en cero.
  `tax_percentage` (el único otro campo que no pasaba ya por `.toFixed(2)`)
  recibió el mismo tratamiento por si el visitante escribe más de 2
  decimales en el impuesto.
- Verificado en vivo reproduciendo el escenario exacto (110.20g de material
  a $330/carrete): antes → 400, después → 200 y descarga real del PDF. No
  se tocó backend — la suite de `quotes` (165 tests) sigue en verde sin
  cambios, typecheck de frontend limpio.

### Rediseño visual: paleta nueva, tema claro/oscuro, i18n removido ✅ (completo — 2026-09-16)

A petición explícita del usuario: nueva paleta de marca (`#040D12 · #183D3D
· #5C8374 · #93B1A6`, reemplaza el morado/naranja anterior), soporte de
tema claro **y** oscuro (antes solo existía oscuro), y remoción completa
de la infraestructura de idioma inglés — la app es exclusivamente español
México de aquí en adelante. Detalle completo de la metodología de contraste
y los tokens en `.claude/commands/visual-identity.md` (reescrito).

- **Sistema de temas**: `frontend/src/composables/useTheme.ts` aplica
  `data-theme="dark"|"light"` en `<html>`, persiste en `localStorage`, y
  sigue `prefers-color-scheme` cuando no hay elección guardada (con
  respaldo puramente CSS por si JS tarda). Botón de sol/luna en el
  sidebar (`AppLayout.vue`). `style.css` redefine las variables de
  `@theme` de Tailwind v4 bajo `:root[data-theme='light']`.
- **Los roles de acento se invierten entre temas, no es un error**: de los
  4 colores, solo `#93B1A6` pasa WCAG AA como texto/ícono suelto sobre los
  dos fondos oscuros de la app (`#040D12` y `#183D3D`) a la vez — por eso
  es el acento en tema oscuro. Como texto sobre blanco da 2.31:1 (falla),
  así que en tema claro el acento pasa a `#183D3D` (11.84:1 sobre blanco).
  Cada combinación se verificó con la fórmula de contraste WCAG real, no
  a ojo — tabla completa en el skill.
- **Tokens nuevos**: `--color-fg` (texto principal, reemplaza `text-white`
  nativo de Tailwind — un valor fijo no puede pasar AA en los dos temas) y
  `--color-danger`/`--color-success`/`--color-warning` (mismo problema:
  `text-red-400` pasa en oscuro y falla en claro, `text-red-700` al revés
  — los tokens cambian de valor por tema). Las insignias con su propio
  fondo claro/oscuro (`bg-red-100 text-red-700`, `bg-red-900/40
  text-red-300`) son autocontenidas y no se tocaron, ya funcionan igual en
  los dos temas.
- **~140 usos de `text-white`/`bg-white`/`border-white` en 16 archivos**
  migrados a `text-fg` (o a `text-accent-ink` en los casos donde el
  elemento va sobre un fondo *sólido* de marca, ej. el logo del sidebar —
  usar `fg` ahí habría dejado texto casi invisible sobre `#93B1A6`).
- **Bug preexistente encontrado y corregido de paso**: `text-charcoal` — un
  token que nunca existió en `@theme` — estaba en **17 archivos** (todas
  las vistas admin principales, `OrderDetailView`, `AppInput`, `AppAlert`,
  `AppToast`, `AuthLayout`). No se notaba porque el texto heredaba el
  color del `body` por cascada CSS, pero era fràgil: cualquier contenedor
  con color propio lo habría roto en silencio. Todo migrado a `text-fg`.
- **Bug de contraste real encontrado en `StatusBadge.vue`**: el estado
  `PENDING_ANALYSIS` usaba `bg-slate-800/60 text-slate-700` — texto oscuro
  sobre fondo oscuro, 1.41:1 de contraste (invisible en la práctica).
  Corregido a `bg-slate-100` para que coincida con el patrón de sus 12
  estados hermanos (9.45:1).
- **`StlViewer.vue` (visor 3D de STL) ya no hardcodea hex de una paleta
  vieja**: el fondo de la escena (`0x412b6b`, morado de la iteración
  anterior) y el color del material (`0xf25912`, naranja de la iteración
  anterior) ahora se leen en vivo de `--color-surface-alt`/`--color-brand`
  vía `getComputedStyle()` — Three.js no puede leer `var(--color-x)`
  directamente. La escena se reconstruye si el usuario cambia de tema
  mientras ve un modelo.
- **i18n removido por completo**: `vue-i18n` desinstalado, `src/i18n/`
  (locales es/en) y `LanguageSwitcher.vue` eliminados, `.use(i18n)` quitado
  de `main.ts`. Auditado antes de borrar: `$t()`/`useI18n` solo se usaban
  dentro del propio `LanguageSwitcher.vue`, ninguna otra vista lo
  consumía realmente (la infraestructura nunca se adoptó más allá del
  selector). `<html lang="en">` corregido a `lang="es-MX"`.
- `manifest.json`/`theme-color` de `index.html` actualizados de un azul
  (`#2563EB`) y fondo (`#111827`) que ya eran de una iteración anterior a
  esta — ahora siguen el tema activo en vivo (`useTheme.ts` actualiza el
  `<meta name="theme-color">` al cambiar de tema).
- Bundle de producción bajó de ~257 KB a ~163 KB en el chunk principal
  solo por quitar `vue-i18n` (nunca se usaba).
- Verificado: `npm run build` (typecheck + build) limpio, sin
  `text-white`/`text-charcoal`/hex de paleta vieja restantes en `src/`
  (barrido completo con grep antes de dar por cerrado). No se tocó
  backend — 842 tests de backend sin cambios.

### Segunda paleta + vuelta a un solo tema oscuro ✅ (completo — 2026-09-18)

A petición explícita del usuario, un día después del rediseño anterior:
paleta nueva (`#EAEFEF · #BFC9D1 · #25343F · #FF9B51`) y **se quita el
tema claro** — "necesito que el proyecto esté en dark, sea oscuro, así no
lastima la vista". Ya no hay selector de tema ni `data-theme` en `<html>`.

- `frontend/src/composables/useTheme.ts` eliminado por completo — junto
  con el botón de sol/luna en `AppLayout.vue`, el `initTheme()` de
  `main.ts` y el `watch(theme, reinit)` de `StlViewer.vue`. Un solo bloque
  de tokens en `style.css`, sin `:root[data-theme='light']` ni `@media
  (prefers-color-scheme: light)`.
- Tokens: fondo/superficie derivados del único color oscuro de la paleta
  (`#25343F`) para mantener la jerarquía de elevación — `--color-ink`
  `#1A242C` (más oscuro), `--color-surface` `#25343F` (de la paleta),
  `--color-surface-alt` `#31434F` (derivado, hover/visor 3D). Acento
  `--color-brand: #FF9B51`, texto `--color-fg: #EAEFEF`, texto secundario
  `--color-line: #BFC9D1`. Contraste verificado con la fórmula WCAG: `fg`
  sobre `surface` → 11.02:1, `brand` sobre `surface` → 6.13:1, todos AA o
  mejor.
- **El naranja de acento no sirve en el PDF de cotización** (papel
  blanco): `#FF9B51` sobre blanco da 2.09:1, falla incluso como componente
  UI. `pdf_service.py` usa `#25343F` (12.79:1 sobre blanco) para
  encabezados/líneas/fila de total, igual que hacía con el verde oscuro de
  la paleta anterior — el PDF nunca reflejó el acento de marca
  directamente, solo el tono oscuro de la paleta activa.
- `StlViewer.vue` (`cssColor()`), `index.html` (`theme-color`) y
  `manifest.json` (`background_color`/`theme_color`) actualizados a los
  valores nuevos — mismo barrido de greps que la vez anterior para
  confirmar cero hex de la paleta previa restante en frontend y backend.
- `.claude/commands/visual-identity.md` reescrito para un solo tema (ya no
  documenta la mecánica de inversión de acento entre temas claro/oscuro,
  que dejó de existir).
- Verificado: `npm run build` limpio, `pytest apps/quotes/` (10 tests de
  PDF) en verde. No se tocó backend fuera de los 6 hex de
  `pdf_service.py`.

### PDFs a blanco y negro puro ✅ (completo — 2026-09-18)

A petición explícita del usuario, los PDFs generados por `pdf_service.py`
(cotización real y estimado de la calculadora pública) ya no usan ningún
color de marca — solo escala de grises. Los 6 colores del documento fluían
ya por 6 constantes centralizadas (`COLOR_PRIMARY/ACCENT/LIGHT/BORDER/
TEXT/MUTED`), así que fue solo cambiar sus valores: `#000000` (texto,
encabezados, fila de total), `#595959` (subtítulos/pie, 7:1 sobre blanco),
`#F2F2F2` (renglones alternos), `#CCCCCC` (líneas de tabla). Contraste
verificado con la fórmula WCAG. `pytest apps/quotes/` (10 tests de PDF) en
verde sin cambios.

### Precio psicológico (charm pricing) + enlace de políticas quitado del PDF ✅ (completo — 2026-09-18)

Dos cambios al PDF de cotización, a petición del usuario.

- **Enlace `tonko.mx/policies` quitado de los 3 avisos del PDF**
  (`pdf_service.py`) — el usuario no quería que el PDF trajera el enlace,
  solo que informara que existen políticas. El texto ahora es "Precios y
  tiempos sujetos a nuestras políticas y restricciones vigentes." sin URL.
- **Precio psicológico (left-digit bias / charm pricing) en el total real
  que se cobra** — antes de tocar código se confirmó con el usuario el
  alcance exacto (dos preguntas: dónde aplica y qué tan grande es el
  salto), porque cambia el monto que paga el cliente, no solo un formato
  visual:
  - `QuoteCalculatorService.calculate()` (`quotes/services.py`) sube el
    `total_price` final al peso siguiente terminado en `.99` — nunca cobra
    menos de lo calculado, el salto máximo es de `$0.99`
    (`_charm_round()`). Ej: `$4,114.27 → $4,114.99`.
  - Nuevo campo `Quote.rounding_adjustment` (migración
    `quotes/migrations/0006_quote_rounding_adjustment.py`) — cuánto se
    sumó exactamente. Se expone como su propia línea condicional en el
    desglose (solo si es mayor a `$0`, mismo patrón que Riesgo/Depreciación)
    en el PDF (ambas copias), `AdminOrderDetailView.vue`,
    `AdminQuickQuoteView.vue` y `OrderDetailView.vue` — así
    `Subtotal + Ganancia − Descuento + IVA + Ajuste de precio` siempre
    suma exacto al `TOTAL`, sin dejar una diferencia de centavos sin
    explicar (relevante porque este negocio ya construyó su reputación de
    UI mostrando desgloses exactos — un total "misterioso" habría sido
    peor que no tener precio psicológico).
  - `QuoteService.accept_quote()`: al recalcular el total con descuento
    (pago completo y/o código), resta primero `rounding_adjustment` para
    recuperar el precio exacto antes de aplicar el descuento sobre la base
    correcta, y vuelve a aplicar `_charm_round()` sobre el nuevo total con
    descuento — el monto que el cliente termina pagando también queda
    terminado en `.99`.
  - Deliberadamente fuera de alcance: el cotizador público
    (`PublicQuoteView.vue`, la calculadora de costos en vivo) no usa
    `QuoteCalculatorService` — calcula todo del lado del cliente con sus
    propias reglas, así que el precio psicológico no aplica ahí.
  - `docs/business/05-cost-calculator.md` (fórmula oficial),
    `docs/architecture/03-database-design.md`, `04-api-specification.md` y
    `docs/sql/schema.sql` actualizados con el campo y la fórmula nuevos.
  - Tests actualizados a los nuevos totales esperados (`quotes/tests/`) —
    842 tests de backend pasando, `npm run build` limpio.
  - **Corrección el mismo día**: el usuario aclaró que `rounding_adjustment`
    debe quedar "bajo el agua" para el cliente, no solo sin renderizar en
    la UI. `QuoteSerializer` (el que usa `AdminOrderDetailSerializer.
    get_active_quote`) sigue exponiéndolo para el admin; nuevo
    `QuoteCustomerSerializer` (mismos campos, sin `rounding_adjustment`) se
    usa en `QuoteDetailView`/`OrderQuoteListView` cuando
    `request.user.is_admin` es `False` — antes el cliente ya podía verlo
    en la respuesta JSON cruda (network tab) aunque el frontend no lo
    pintara. `PublicManualEstimateView` también lo descarta de su
    respuesta (`result.pop("rounding_adjustment", None)`) — un visitante
    anónimo tampoco debe verlo. La línea "Ajuste de precio" se quitó de
    `OrderDetailView.vue` (cliente) y de la copia cliente del PDF (ambos
    métodos de `pdf_service.py`) — solo sigue visible en
    `AdminOrderDetailView.vue`, `AdminQuickQuoteView.vue` y la copia admin
    del PDF. 842 tests de backend siguen pasando, `npm run build` limpio.

### Auto-registro público eliminado ✅ (completo — 2026-09-20)

Decisión explícita del usuario: "Este proyecto solo será para mí, lo
correría de manera local... son mis propios clientes" — no necesita que
los clientes se auto-registren, el admin ya los da de alta directamente al
capturar un pedido (pestaña "Cliente nuevo" en `AdminOrderCreateView.vue`,
que ya existía y usa `RegisterService` internamente sin pasar por ningún
formulario público). Se confirmó el alcance con el usuario antes de tocar
código porque revierte una decisión documentada de la auditoría del
2026-07-16 ("el proyecto se trata como de cara al público"): el login por
OTP se queda intacto (recomendado — el cliente sigue necesitando entrar
para aceptar/rechazar cotización, subir comprobante, capturar dirección,
dejar reseña; eso no lo resuelve un aviso de WhatsApp por sí solo), solo
se quita la puerta de **auto-registro**.

- **Backend**: `POST /api/v1/auth/register/` eliminado —
  `RegisterView`/`RegisterSerializer`/`RegisterThrottle` borrados (dead
  code, nada más los usaba) y la ruta quitada de `authentication/urls.py`.
  `RegisterService` (usado internamente por `AdminOrderCreateView`) se
  queda intacto — solo se quitó la puerta pública encima. Rate de
  `"register"` quitado de `DEFAULT_THROTTLE_RATES`.
- **Frontend**: `RegisterView.vue` y la ruta `/register` eliminadas; los
  enlaces "Regístrate aquí" (`LoginView.vue`, `LandingView.vue`) quitados;
  "Crear cuenta para pedir" en `PublicQuoteView.vue` (la calculadora
  pública) cambió a "Iniciar sesión para pedir" → `/login`, ya que ya no
  hay a dónde mandar a alguien a crear su propia cuenta.
- Tests de `RegisterView`/`RegisterSerializer` eliminados (los de
  `RegisterService` se quedan, sigue en uso). 832 tests de backend
  pasando (antes 842 — los 10 que cubrían el endpoint borrado), `npm run
  build` limpio. Verificado en vivo: `POST /auth/register/` → 404;
  `POST /admin/orders/create/` con `customer_phone` de un cliente sin
  cuenta → crea la cuenta y el pedido en una sola llamada, sin que el
  cliente pase por ningún formulario.

### Eliminar pedidos de prueba ✅ (completo — 2026-09-20)

Petición del usuario: poder borrar un pedido creado por equivocación (ej.
uno de pruebas) — antes no existía ningún endpoint de eliminación, solo
"Cancelar" (marca `CANCELLED`, se queda visible en listas/reportes).

- `Order` ya tenía `is_deleted`/`deleted_at` (mismos campos que
  `SoftDeleteModel`, declarados a mano) y **todo el código ya filtraba
  `is_deleted=False`** en selectors, dashboard y jobs — solo faltaba el
  endpoint que pusiera esa bandera en `True`. Eliminación siempre lógica,
  nunca física: `Quote`/`Payment`/`RequestFile`/`OrderEvent` tienen
  `on_delete=RESTRICT` sobre `order`, así que un `DELETE` real de la fila
  fallaría o rompería el historial — un soft-delete es una simple
  actualización, no toca esas relaciones.
- `OrderService.delete_order()` (`orders/services.py`) — bloqueado si el
  pedido tiene algún `Payment` con `payment_status=CONFIRMED`: un pedido
  con dinero real de por medio no se borra, se cancela. Un pago `PENDING`
  (aún no confirmado) sí permite borrar.
- `DELETE /api/v1/admin/orders/{order_id}/` — método nuevo en
  `AdminOrderDetailView` (mismo endpoint que el `GET` de detalle, solo
  verbo distinto), admin-only. Al quedar `is_deleted=True`, el propio
  `get_order_by_id()` ya no lo encuentra — un segundo intento de borrar el
  mismo pedido da 404, no 400 (el 400 de "ya está eliminado" en el
  service solo se alcanza si algo más llama a `delete_order()` con un
  `Order` ya cargado en memoria).
- Frontend: botón "Eliminar pedido" en `AdminOrderDetailView.vue` (junto a
  "Cancelar pedido", siempre visible — el backend decide si se puede),
  modal de confirmación explicando que es para limpiar pruebas y que un
  pedido con pagos confirmados no se puede borrar (usar "Cancelar" en su
  lugar); redirige a la lista de pedidos al terminar, igual que "Cancelar
  pedido". `deleteOrderAdmin()` nuevo en `adminService.ts`.
- Tests nuevos en `orders/tests/test_services.py` y `test_views.py`
  (marca `is_deleted`, bloqueo con pago confirmado, permitido con pago
  pendiente, 403 para cliente, 404 tras eliminar). 842 tests de backend
  pasando, `npm run build` limpio. Verificado en vivo: crear pedido de
  prueba → `DELETE` → `GET` del mismo id da 404.

### Eliminar varios pedidos a la vez ✅ (completo — 2026-09-20)

Extensión del punto anterior: el usuario pidió poder seleccionar varios
pedidos y borrarlos juntos, no uno por uno.

- `OrderService.delete_orders(order_ids)` (`orders/services.py`) — llama
  a `delete_order()` por cada id de forma **independiente** (no es una
  sola transacción): si uno falla (pago confirmado, no encontrado, ya
  eliminado) los demás igual se eliminan. Retorna
  `{"deleted": [...ids], "failed": [{"id", "reason"}, ...]}` para que el
  admin sepa exactamente cuáles no se pudieron borrar y por qué.
- `POST /api/v1/admin/orders/bulk-delete/` (`AdminBulkDeleteOrdersView`,
  admin-only) — `BulkDeleteOrdersSerializer` valida `order_ids` (lista de
  UUIDs, 1 a 200).
- Frontend (`AdminOrderListView.vue`): checkbox por fila (con
  `@click.stop` para no disparar la navegación del `RouterLink` que
  envuelve el resto de la fila) + "Seleccionar todos en esta página".
  Barra de selección con contador y botón "Eliminar seleccionados" cuando
  hay algo marcado. El toast final distingue éxito total ("N pedidos
  eliminados") de éxito parcial ("N eliminados, M no se pudieron
  eliminar: <razón>"), usando `deleted`/`failed` de la respuesta —
  ninguna operación se pierde en silencio. `bulkDeleteOrdersAdmin()`
  nuevo en `adminService.ts`.
- Tests nuevos en `orders/tests/test_services.py` y `test_views.py`:
  borrado múltiple exitoso, un pedido bloqueado no impide que los demás
  se borren, id inexistente se reporta como fallido, lista vacía/UUID
  inválido dan 400, cliente no puede usar el endpoint. 850 tests de
  backend pasando (antes 842), `npm run build` limpio. Verificado en
  vivo: crear 2 pedidos de prueba → `POST bulk-delete/` con ambos ids →
  los dos responden 404 al consultarlos después.

### Eliminar descuentos/materiales + alta y baja de usuarios ✅ (completo — 2026-10-06)

- **Buscador de "Crear pedido" (admin) por nombre, no solo teléfono** —
  `authentication/selectors.py: get_all_users()` ahora filtra por
  `first_name`/`last_name`/`phone` (antes solo `phone__icontains`) vía `Q`.
  Label/placeholder del buscador en `AdminOrderCreateView.vue` actualizados
  a "Buscar por nombre"; al seleccionar un cliente el campo ahora muestra
  su nombre, no su teléfono.
- **Eliminar códigos de descuento de verdad** — el `DELETE` de
  `/admin/discounts/{id}/` solo desactivaba (`is_active=False`) desde la
  auditoría del 2026-07-11, que había corregido un bug de etiqueta
  engañosa ("Desactivar" que en realidad borraba). Ahora hace lo que dice:
  `DiscountService.delete_discount_code()` borra la fila, bloqueado con
  `ValueError` → 400 si el código ya tiene usos (`current_uses > 0`) —
  `DiscountRedemption.discount_code` es `on_delete=RESTRICT` a propósito,
  para no perder el histórico de descuentos aplicados a pedidos reales.
  "Desactivar"/"Activar" se separaron a su propio endpoint
  (`PATCH /admin/discounts/{id}/active/`, `DiscountService.set_active()`)
  en vez de seguir usando el verbo DELETE para eso.
  `AdminDiscountsView.vue` ahora tiene los tres botones independientes:
  Editar, Desactivar/Activar (reversible) y Eliminar (con su propio modal
  de confirmación, aviso de que un código usado no se puede borrar).
- **Eliminar materiales** — el backend ya tenía `DELETE
  /admin/materials/{id}/` funcionando como borrado real desde siempre
  (`Material` no tiene ninguna FK `RESTRICT` apuntándole, solo
  `MaterialPriceHistory` en `CASCADE`), pero nunca se conectó un botón en
  la UI. `AdminMaterialsView.vue` ganó "Eliminar" junto a "Editar" + modal
  de confirmación (sugiere "Agotado" como alternativa si solo se quedó sin
  stock temporalmente).
- **Alta y baja de usuarios desde el panel** — antes `/admin/users/` solo
  tenía `GET` (listar) y `PUT .../role/` (cambiar rol), sin forma de crear
  ni quitar una cuenta directamente desde esa vista (la única alta posible
  era indirecta, vía "Cliente nuevo" al crear un pedido). Nuevo
  `AdminUserService` en `authentication/services.py`:
  - `create_user()` — a diferencia de `RegisterService` (que absorbe en
    silencio un teléfono/correo duplicado para no revelar si una cuenta
    existe, pensado para un flujo de registro), aquí el llamante ya es
    admin autenticado: duplicado reporta error claro. Permite crear con
    rol `ADMIN` directo si se especifica.
  - `delete_user()` — baja lógica, nunca física: `Order`/`Review`/
    `DiscountRedemption.customer` son `on_delete=RESTRICT`, un `DELETE`
    real fallaría o rompería el historial en cuanto el usuario tuviera un
    solo pedido. Marca `is_deleted=True` **y** `is_active=False` — lo
    segundo es lo que de verdad le bloquea el login (`OTPService` ya
    filtraba por `is_active`, no por `is_deleted`). Bloqueado con
    `ValueError` si el admin intenta eliminarse a sí mismo.
  - `POST`/`DELETE` nuevos en `AdminListUsersView`/`AdminRetrieveUserView`
    (mismas URLs ya existentes, solo verbos nuevos — sin rutas nuevas).
  - `AdminUsersView.vue`: botón "+ Agregar usuario" (modal con nombre,
    apellido, teléfono, correo opcional, rol) y "Eliminar" por fila (modal
    de confirmación, aclara que los pedidos/pagos del cliente se
    conservan para el historial).
- Tests nuevos en las 3 apps (selectors de búsqueda por nombre, servicios
  y vistas de descuentos/usuarios — creación, bloqueo por autoeliminación,
  bloqueo por código ya usado, 403/404). 875 tests de backend pasando
  (antes 850), `npm run build` limpio.

### Selección múltiple para descuentos, materiales y usuarios ✅ (completo — 2026-10-06)

Mismo patrón de selección múltiple que ya existía para pedidos
(`AdminOrderListView.vue`/`OrderService.delete_orders()`, sección "Eliminar
varios pedidos a la vez") replicado en las tres vistas del punto anterior —
checkbox por fila, "Seleccionar todos", barra de selección con contador y
"Eliminar seleccionados" con su propio modal.

- `DiscountService.delete_discount_codes()`, `MaterialService.
  delete_materials()`, `AdminUserService.delete_users()` — mismo contrato
  que `OrderService.delete_orders()`: no es una transacción única, cada
  elemento se borra de forma independiente reusando el método de borrado
  individual ya existente, así que un fallo (código ya usado, admin
  intentando autoeliminarse) no bloquea el resto. Retornan
  `{deleted: [...], failed: [{id, reason}, ...]}`.
- Endpoints nuevos (mismo verbo/ruta que `bulk-delete/` de pedidos):
  `POST /admin/discounts/bulk-delete/`, `POST /admin/materials/bulk-delete/`,
  `POST /admin/users/bulk-delete/`. Serializers `BulkDelete*Serializer`
  (lista de UUIDs, 1–200).
- Frontend: las tres vistas comparten el mismo bloque de estado
  (`selectedIds: Set<string>`, `allSelected` computed, `toggleSelect`/
  `toggleSelectAll`) y el mismo patrón de toast final que distingue éxito
  total de parcial — copiado literal del patrón ya probado en
  `AdminOrderListView.vue`, no una reinvención.
- Verificado en vivo con Playwright (no solo `pytest`): login real vía API
  (OTP de desarrollo) + sesión inyectada en `localStorage`, flujo completo
  en las tres vistas — crear 2 registros de prueba → seleccionar ambos →
  "Eliminar seleccionados" → confirmar en el modal → 0 restantes en los
  tres casos. Limpieza posterior confirmó que los 2 usuarios de prueba
  siguen existiendo como fila (baja lógica, `is_deleted=True`,
  `is_active=False`) mientras que materiales y códigos sí se borraron de
  la tabla — comportamiento esperado, documentado en la entrada anterior.
- 889 tests de backend pasando (antes 875 — 14 nuevos: bulk-delete de
  descuentos, materiales y usuarios, cada uno con éxito total/parcial,
  id inexistente, lista vacía y 403 para cliente), `npm run build` limpio.

### Redondeo cambia de precio psicológico (.99) a peso entero ✅ (completo — 2026-10-06)

El usuario reconsideró la decisión del 2026-09-18 al notar que los pagos
son mixtos (efectivo + transferencia, ver `PaymentMethod` en
`payments/models.py`): en efectivo nadie trae los centavos exactos para
completar un total terminado en `.99`, así que esa fricción es garantizada
en cada pago en efectivo, mientras que el efecto psicológico del `.99` es
solo condicional ("depende del cliente"). Se decidió sustituirlo por
redondeo simple al peso entero — nunca estorba, a veces ayuda, contra el
`.99` que a veces ayuda un poco y a veces estorba de verdad.

- `apps/quotes/services.py`: `_charm_round()` → `_round_up_to_whole_peso()`
  — mismo rol exacto (sube el total al entero siguiente, nunca cobra
  menos, salto máximo `$0.99`), ahora con `Decimal.to_integral_value(
  rounding=ROUND_CEILING)` en vez de la aritmética manual de buscar el
  `.99` más cercano. Mismos dos puntos de uso sin cambiar
  (`QuoteCalculatorService.calculate()` y `QuoteService.accept_quote()`
  al recalcular con descuento) — el campo `rounding_adjustment` y toda su
  lógica de exposición condicional al cliente/admin se quedan intactos,
  solo cambió la regla de redondeo.
- `docs/business/05-cost-calculator.md` (fórmula oficial) y
  `docs/architecture/03-database-design.md` actualizados, incluidos los
  3 ejemplos numéricos del documento recalculados a la regla nueva.
- Comentarios "precio psicológico"/`_charm_round` actualizados en los 5
  archivos que los mencionaban (`models.py`, `serializers.py`,
  `views.py`, `pdf_service.py`) y el tooltip correspondiente en
  `AdminOrderDetailView.vue`.
- Tests actualizados a los nuevos totales esperados (2 en
  `quotes/tests/test_services.py`, 2 en `quotes/tests/test_views.py`) —
  889 tests de backend pasando sin cambios en el resto, `npm run build`
  limpio.

### Sugerencia de "transferencia combinada" al confirmar pago manual ✅ (completo — 2026-10-06)

Contexto de la conversación: el usuario preguntó si convenía "mezclar o
combinar cotizaciones" cuando un cliente pide dos pedidos a la vez —
recomendación: nunca fusionar el costeo (`Order`/`Quote` son "una pieza,
un desglose", fusionar pierde trazabilidad), pero sí facilitar que paguen
ambos con **una sola transferencia** y el admin lo documente al confirmar
cada pago por separado.

Al revisar el código para implementarlo se encontró que **la confirmación
manual de pago (`POST /admin/orders/{id}/payments/manual-confirmation/`)
nunca tuvo interfaz en el frontend** — el endpoint ya existía en el
backend desde antes, pero sin ningún botón que lo llamara. Se construyó
desde cero como parte de este cambio:

- `AdminOrderDetailView.vue`: nuevo botón "Registrar pago manual" bajo la
  tarjeta "Cotización activa" (visible salvo `FULLY_PAID`/`REFUNDED`), con
  modal (tipo de pago, método, monto, notas) que llama al endpoint ya
  existente — esto era el requisito para que la sugerencia de la Opción 1
  tuviera dónde vivir.
- **La Opción 1 en sí**: nuevo endpoint de solo lectura
  `GET /admin/orders/{order_id}/payments/other-pending/`
  (`AdminOtherPendingPaymentsView`, `payments/selectors.py:
  get_other_pending_payments_for_customer()`) — al abrir el modal, si ese
  mismo cliente tiene otro pedido con pago pendiente, aparece un aviso:
  *"Este cliente también tiene pago pendiente en: [pedido] — ¿es la misma
  transferencia?"* con un botón que llena el campo de notas con la
  referencia cruzada (*"Transferencia combinada con pedido "X""*). Es solo
  una ayuda de captura — si la consulta falla, el formulario sigue usable
  sin ella; no cambia nada en base de datos más allá de lo que el admin ya
  podía escribir a mano.
- Tests nuevos: selector (aísla por cliente, excluye el pedido actual,
  excluye no-pendientes/eliminados/de otro cliente) y vista (200 con/sin
  sugerencias, 404 pedido inexistente, 403 cliente). 899 tests de backend
  pasando (antes 889), `npm run build` limpio.
- Verificado en vivo con Playwright + datos reales (2 pedidos aceptados
  del mismo cliente vía `QuoteService`): modal muestra la sugerencia,
  clic en la fila llena las notas con el texto exacto esperado, "Registrar"
  confirma el pago y el pedido pasa a `DEPOSIT_PAID` — confirmado
  consultando la base de datos directamente, no solo la UI.

### Auditoría con las 6 skills instaladas: doble clic duplicaba 8 tipos de registro ✅ (completo — 2026-10-07)

A petición del usuario, revisión de toda la app usando `code-reviewer`,
`senior-security`, `senior-backend`, `senior-frontend`, `ui-ux-pro-max` y
`webapp-testing` (instaladas el 2026-10-06). Las skills en sí son plantillas
genéricas (Node/React/Next.js) poco acopladas a este stack Django+Vue, así
que se usaron como checklist/lente de revisión, no como scripts ejecutables
— la auditoría real fue manual, dirigida por esos checklists.

- **Hallazgo real (code-reviewer + senior-security), confirmado y
  corregido**: el guard `if (loading.value) return` contra doble clic — ya
  establecido como convención del proyecto desde el hallazgo "Doble clic
  duplicaba el pedido" (2026-07-17) — faltaba en 8 handlers de creación sin
  protección de unicidad en el modelo (`Printer`, `Holiday`,
  `LaborTaskType`, `Material`, `InternalNote` no tienen constraint única;
  `Shipment.order` es `OneToOneField`, un doble envío ahí da `IntegrityError`
  feo en vez de un error limpio): `AdminPrintersView.handleSave`,
  `AdminConfigView.handleCreateHoliday`, `AdminLaborTaskTypesView.handleSave`,
  `AdminMaterialsView.handleSave`, `AdminOrderDetailView.handleCreateShipment`,
  `AdminOrderDetailView.handleAddNote`, `AdminDiscountsView.handleSave`,
  `AdminUsersView.handleCreate` (estos dos últimos de menor severidad —
  el backend ya rechaza duplicados por `código`/`teléfono` únicos, pero el
  guard evita el error autoinfligido). Verificado en vivo con Playwright:
  doble clic programático (`dispatch_event` sin esperar entre ambos, el
  escenario que antes sí duplicaba) en "Nueva impresora" → antes del fix
  habría creado 2 filas, después del fix crea 1 sola.
- Quedan deliberadamente sin el guard (idempotentes o ya protegidos por
  validación del backend, sin riesgo real de duplicar nada): los 4
  `handleBulkDelete`, los toggles optimistas (`handleToggleMaterial`,
  `handleToggleColor`, `handleActivate`, `handleRoleChange`),
  `handleCancel`/`handleDelete`/`handleRevert`/`handleMarkDelivered` de
  pedidos (transiciones validadas por `OrderStatusTransitionService`, un
  segundo clic solo repite un error limpio, no duplica nada).
- **`except Exception` genérico (8 ocurrencias)** revisadas una por una:
  las 8 están en contextos donde es el patrón correcto a propósito —
  envío de WhatsApp/email (cualquier falla de red/HTTP se loggea y se
  trata como "no se pudo enviar", sin tumbar al que llama), jobs en lote
  (`orders/jobs.py`, un registro con error no debe abortar el resto del
  lote) y el efecto secundario no crítico de recompensa de lealtad al
  entregar un pedido. Las 8 loggean el detalle completo del error — no es
  un catch-all silencioso, es resiliencia deliberada. Sin cambios.
- **`select_for_update()`** confirmado presente en los 4 puntos que ya lo
  necesitaban (loyalty, payments, production, quotes) — sin huecos nuevos.
  Nota aceptada, no corregida: ninguna operación de creación (incluida la
  confirmación manual de pago de la sección anterior) tiene protección de
  idempotencia a nivel de servidor contra doble envío — el único resguardo
  real es el guard del frontend. Aceptable para una herramienta interna de
  un solo admin; un rediseño con idempotency-key sería desproporcionado
  para el riesgo real.
- **IDOR**: confirmado que las 6 apps con recursos propiedad del cliente
  (orders, payments, production, quotes, reviews, shipping) usan
  `IsOwnerOrAdmin`/`is_owner_or_admin()` en cada vista que lo necesita; las
  apps con `permission_classes=[IsAuthenticated]` sin `IsAdmin`
  (loyalty/materials/faq/configuration/notifications) no reciben ningún id
  de recurso ajeno desde la URL — sin superficie de IDOR nueva.
- **N+1**: `select_related`/`prefetch_related` confirmado presente en los
  selectors de orders/payments/quotes más consultados — consistente con la
  auditoría previa del 2026-07-11, sin regresión.
- **Hallazgo de accesibilidad (ui-ux-pro-max), reportado sin corregir
  — pendiente de decisión del usuario sobre alcance**: 12 pares
  `<label>`/`<select>` o `<label>`/`<textarea>` en el panel admin (patrón
  `<label class="block text-xs text-line mb-1">` repetido, incluido el
  modal nuevo de pago manual) no están asociados con `for`/`id` —
  funcionan visualmente pero un lector de pantalla no los vincula al
  control. Es un patrón preexistente y sistemático en los 12 casos, no
  algo introducido en esta sesión; corregirlo implica tocar los 12
  archivos a la vez.
- 899 tests de backend sin cambios (el fix fue 100% frontend), `npm run
  build` limpio.

### STL ya no se guarda en el servidor — el cliente lo manda por WhatsApp ✅ (completo — 2026-10-16)

Contexto: al platicar sobre despliegue gratuito, el disco no persistente de
casi cualquier hosting gratis (Render/Railway free) hacía que los STL
subidos se perdieran en cada redeploy — la solución típica es un storage
externo (Cloudinary/R2). El usuario aclaró que no hace falta resolver eso:
"esto únicamente funcionará para mí, es para uso personal" — decisión
confirmada explícitamente: el cliente le manda el archivo 3D por
WhatsApp/correo fuera de la app, igual que ya funciona "Enlace web"
(`WEB_MODEL`, el cliente manda un link, no el archivo).

- `RequestType.PRINTABLE_FILE` se queda igual (no se tocó el enum —
  "no modificar estados" — un pedido con ese tipo sigue existiendo y
  significa "el cliente tiene su propio archivo 3D"), pero ya no ofrece
  subir el archivo dentro de la app — ni al crear el pedido
  (`OrderCreateView.vue`, `AdminOrderCreateView.vue`) ni después desde el
  detalle (`OrderDetailView.vue`, antes permitía "+ Agregar archivo 3D").
  En los tres puntos aparece un aviso ("El archivo no se sube aquí —
  envíamelo por WhatsApp") en vez del selector de archivo.
- **Defensa también en el backend**, no solo en la UI:
  `OrderFileListUploadView.post()` (`orders/views.py`) — la rama de subida
  real (multipart, `request.FILES`, la que sí guarda bytes en
  `default_storage`) ya solo acepta imágenes (`.jpg/.jpeg/.png/.webp`),
  quitadas `.stl/.obj/.3mf` de `allowed_extensions`. La otra rama (JSON con
  `file_url` + metadatos, usada por "Enlace web") sigue intacta — ahí nunca
  se guardó el archivo en el servidor, solo una referencia a una URL
  externa, así que no violaba la decisión del usuario.
- Archivos STL ya existentes en `backend/media/orders/` (de pedidos de
  antes de este cambio) **no se borraron** — la decisión fue "ya no
  guardar más", no "borrar lo que ya había". Si se quiere limpiar ese
  histórico, es una acción aparte y explícita.
- `StlViewer` (visor 3D en el detalle de pedido) sigue funcionando igual
  para los pedidos viejos que sí tienen un STL guardado — simplemente no
  aparece en pedidos nuevos, porque nunca llega un STL que mostrar.
- Tests nuevos en `orders/tests/test_views.py`: una subida multipart real
  de `.stl` ahora responde 400 aunque el pedido sea `PRINTABLE_FILE`; una
  subida real de imagen sigue respondiendo 201. 901 tests de backend
  pasando (antes 899), `npm run build` limpio. Verificado en vivo con
  Playwright: al elegir "Archivo 3D" en "Crear pedido" ya no aparece
  ningún `<input type="file">`, solo el aviso — y el pedido se crea
  normalmente sin archivo adjunto.

### Portal de cliente eliminado — todo se maneja desde el admin, WhatsApp es solo notificación ✅ (completo — 2026-10-16)

Decisión explícita del usuario, en el contexto de buscar despliegue
gratuito: "ya ningún cliente va a iniciar sesión en el sitio, lo que sí es
que se le va a notificar mediante WhatsApp." El OTP por WhatsApp Business
API dejó de ser necesario — ni para clientes (ya no entran) ni para el
propio admin (una contraseña es más simple y no depende de aprobación de
Meta). Se evaluó también conectar n8n + un bot de IA para responder al
cliente por WhatsApp — descartado por ahora: resuelve un problema que
todavía no existe (volumen de mensajes) a costa de reintroducir justo la
complejidad que esta sesión completa estuvo quitando, mediada por una IA
en vez de por el admin.

Implementado en 5 fases:

**Fase 1 — Login del admin por contraseña.** Nuevo
`POST /api/v1/auth/login/` (`LoginView`, `LoginSerializer`, `LoginThrottle`
10/hora) — `django.contrib.auth.authenticate()` sobre el `User` existente
(ya soporta contraseña vía `AbstractBaseUser`/`UserManager`, no fue
necesario tocar el modelo). Rechaza con el mismo mensaje genérico si el
teléfono no existe, la contraseña es incorrecta, o el usuario no es admin
— sin pistas de cuál de las tres falló. El superusuario ya tenía contraseña
utilizable desde `createsuperuser`. `LoginView.vue` reescrita (teléfono +
contraseña, sin OTP); `OtpView.vue` y las funciones `sendOtp`/`verifyOtp`
del frontend eliminadas — el backend OTP se deja intacto (sin uso real,
pero no estorba) por si se reactiva para otro propósito más adelante.

**Fase 2 — Aceptar/rechazar cotización desde el admin.**
`QuoteService.accept_quote()`/`reject_quote()` (`quotes/services.py`)
aceptan ahora también a `user.is_admin`, no solo al dueño del pedido — el
parámetro `user` pasó a significar "quien hace clic" (cliente o admin), no
necesariamente el dueño. El descuento/código (`DiscountService.
apply_discount`) se sigue atribuyendo siempre a `order.customer`, nunca al
admin que actúa en su nombre, para no romper códigos personales ni el
histórico de redenciones. `AdminOrderDetailView.vue`: mismo patrón que ya
usaba el cliente (anticipo 50%/pago completo/código de descuento/rechazar
con motivo) trasplantado a la tarjeta "Cotización activa".

**Fase 3 — Dirección de envío capturada por el admin.** Nuevo
`AdminSetShippingAddressView` (`POST /admin/orders/{id}/shipping-address/`,
`shipping/views.py`) — compone dos servicios que YA aceptaban cualquier
`user` como parámetro (`ShippingAddressService.create_address`,
`OrderService.assign_shipping_address`), solo que antes nada los llamaba
con otro usuario que no fuera `request.user`. Cero cambios a esos
servicios ni al modelo `ShippingAddress` (sigue siendo la libreta de
direcciones completa, no se simplificó a un campo plano — decisión de
mínimo cambio, reutilizar en vez de rediseñar). Tarjeta nueva en
`AdminOrderDetailView.vue`, visible solo si `delivery_method === 'SHIPPING'`
y el pedido aún no tiene dirección asignada.

**Fase 4 — Reseña capturada por el admin.**
`ReviewService.create_review()` (`reviews/services.py`): mismo patrón que
`accept_quote` — parámetro renombrado de `customer` a `user` (quien hace
clic), `not user.is_admin` se suma a la validación de propietario, la
reseña se guarda siempre con `customer=order.customer`. Tarjeta nueva en
`AdminOrderDetailView.vue` (mismas 5 estrellas + comentario que ya existían
para el cliente), visible cuando `order.status === 'DELIVERED'`.

**Fase 5 — Portal de cliente eliminado del frontend.**
`OrderListView.vue`, `OrderCreateView.vue`, `OrderDetailView.vue`
(cliente) y `OtpView.vue` borrados; rutas `/orders`, `/orders/new`,
`/orders/:id`, `/otp` quitadas de `router/index.ts` junto con la rama de
guards `requiresAdmin`/redirecciones a `/orders` (ya no hace falta
distinguir cliente de admin — todo el que entra es admin).
`AppLayout.vue`: el `<template v-if="!auth.isAdmin">` con los links de
cliente desapareció (nav de admin siempre visible), igual que
`ChatWidget` (solo se mostraba a clientes — el componente y su backend de
IA se dejan intactos sin usar, por si se repropone después, no se
borraron). `authStore.isAdmin` eliminado (sin consumidores). En
`orderService.ts` se borraron las funciones que solo usaba el portal de
cliente (`listOrders`, `getOrder`, `createOrder`, `cancelOrder`,
`assignShippingAddress`, `repeatOrder`, `listOrderEvents` — estas tres
últimas sin equivalente admin, esas capacidades dejan de existir: "repetir
pedido" ya no aplica porque el admin simplemente crea uno nuevo a mano) —
se conservan `listOrderFiles`/`uploadOrderFile`/`addWebModelLink`/
`listProductionHistory`/`getReview`/`createReview`, que ahora llama el
admin contra los mismos endpoints de cliente (ya permiten admin vía
`is_owner_or_admin`, sin backend nuevo).

Backend de `/orders/...` (customer-facing, `IsAuthenticated`-only)
deliberadamente **no se borró** — nada lo alcanza ya sin cuenta de cliente
activa y de todos modos el admin sigue llamando varios de esos mismos
endpoints en su propio nombre (ver Fase 5), así que no es código muerto
real.

Tests nuevos/actualizados en `authentication`, `quotes`, `reviews` y
`shipping` (login con contraseña, admin aceptando/rechazando/reseñando en
nombre del cliente, creación de dirección por admin) — 918 tests de
backend pasando (antes 901), `npm run build` limpio. Verificado en vivo de
punta a punta con Playwright: login por contraseña real → aceptar
cotización desde el admin → capturar dirección de envío → capturar reseña
en pedido entregado, confirmado contra la base de datos real en cada paso
(no solo la UI).

**Pendiente para el usuario**: cambiar la contraseña temporal de
verificación por una propia (`python manage.py changepassword <tu_telefono>`,
comando nativo de Django — ya funciona tal cual con `USERNAME_FIELD =
"phone"`, no requirió código nuevo).

### Bug real: ingresos del dashboard contaban pagos de pedidos ya eliminados ✅ (completo — 2026-10-16)

El usuario pidió "reinicia los ingresos, únicamente quiero los ingresos de
los pedidos que ya están cotizados" después de ver `$19,413` de ingresos
este mes sin tener pedidos reales — causado por datos de prueba de las
verificaciones en vivo de esta misma sesión (y una de una sesión anterior,
2026-07-17).

- **Causa real**: la auditoría del 2026-07-11 ya había agregado
  `is_deleted=False` a `monthly_revenue`/`revenue_by_month`
  (`AdminDashboardView`, `orders/views.py`) — pero sobre el propio
  `Payment`, nunca sobre `order__is_deleted`. "Eliminar pedido"
  (`AdminOrderDetailView`) nunca borra sus pagos (no puede — son
  `on_delete=RESTRICT`), así que un pedido de prueba con un pago ya
  confirmado, eliminado después, seguía sumando a los ingresos reales
  indefinidamente. No era un problema introducido hoy — ya existía, solo
  que hasta ahora nadie había eliminado un pedido con un pago confirmado
  real y después mirado el dashboard.
- Mismo hueco encontrado y corregido en
  `AdminCustomerPaymentHistoryView` (`GET /admin/users/{id}/payments/`,
  `total_paid`/`total_orders`/`average_ticket` por cliente).
- Fix: agregar `order__is_deleted=False` a los tres querysets. "Únicamente
  ingresos de pedidos ya cotizados" ya era cierto por construcción (un
  `Payment` no puede existir sin que `QuoteService.accept_quote()` haya
  corrido antes) — el problema nunca fue qué pedidos contaban, sino que
  pedidos *borrados* seguían contando.
- Se encontraron y limpiaron (soft-delete, `is_deleted=True`) 3 pagos
  CONFIRMED huérfanos: $3,561 y $15,852 de esta sesión, más $100.39 de una
  sesión de QA del 2026-07-17 que nadie había limpiado. `monthly_revenue`
  verificado en vivo contra la API real tras el fix: `$0` (correcto — no
  hay pedidos reales todavía).
- Test nuevo en `orders/tests/test_views.py` (reproduce el escenario
  exacto: pedido real + pedido de prueba eliminado con pago confirmado,
  solo el real debe contar) y uno nuevo en `authentication/tests/
  test_views.py` (primera cobertura de `AdminCustomerPaymentHistoryView`,
  antes sin ningún test). 920 tests de backend pasando (antes 918).

### Inicio de sesión eliminado — uso local ✅ (completo — 2026-11-02)

Decisión del usuario: el sistema corre solo en su compu y lo usan él y familiares
de confianza, así que ya no pide inicio de sesión.

- **Backend**: `core/authentication.py: LocalAdminAuthentication` autentica toda
  petición como el primer admin activo, sin credenciales. Se activa con
  `LOCAL_NO_LOGIN=True` en `backend/.env`; `settings.py` lanza
  `ImproperlyConfigured` si se activa con `DEBUG=False`, para que nunca quede
  abierto en producción. Con la bandera en `False` vuelve el JWT de siempre.
  Los endpoints `/auth/login/`, OTP y `token/refresh/` no se tocaron.
- **Frontend**: sin `/login`, sin guards, sin tokens (`api.ts` y `authStore.ts`
  reducidos) y sin botón de cerrar sesión. `/` redirige a `/admin/dashboard`.
  `LoginView`, `LandingView` y `AuthLayout` eliminados.
- Las pruebas ignoran la bandera (`"pytest" in sys.modules`) y siguen probando JWT.
- Si algún día se despliega en internet: `LOCAL_NO_LOGIN=False` y restaurar el login
  desde git (`LoginView`, guards del router, `api.ts`).
- 922 tests de backend pasando, `npm run build` limpio.

### Usuarios: reactivar eliminados + filtro por estado ✅ (completo — 2026-11-02)

- **Bug**: "Agregar usuario" decía "Ya existe un usuario con ese teléfono" para un
  usuario ya eliminado (baja lógica: sigue en la base, oculto en la lista, con el
  teléfono único ocupado). `AdminUserService.create_user()` ahora **reactiva** esa
  misma cuenta con los datos nuevos (conserva su historial de pedidos); el mensaje
  de duplicado de un usuario activo incluye su nombre, y un correo ajeno distingue
  si el dueño está eliminado.
- **Filtro**: `GET /admin/users/?status=active|inactive` (400 si es otro valor;
  sin el parámetro se comporta igual que antes). "Inactivos" incluye a los
  eliminados (siempre quedan con `is_active=False`); `AdminUserSerializer` expone
  `is_deleted`. `AdminUsersView.vue`: fila de botones Todos/Activos/Inactivos,
  badge "Eliminado"/"Inactivo", y los eliminados no muestran selección ni acciones.
- `extractErrorMessage()` (`frontend/src/utils/errors.ts`) reescrito: mensaje
  concreto por caso (sin conexión, 404, 403, 429, 500, errores de campo
  anidados con etiquetas en español).
- 930 tests de backend pasando, `npm run build` limpio.

### Marca Tonko ✅ (completo — 2026-11-09)

Nombre "Tonko" ("Detalles que se cuidan."). Fuente de verdad: el manual de marca del usuario
(PDF, 2026-11-10) — paleta cobalto #2B4EFF, coral #FF6F61, crema #F6F0E4, tinta #17172B, lima
#D4F34A; Fredoka Bold (nombre y títulos) y Manrope (texto), vía `@fontsource`. Tema oscuro sobre tinta (`style.css`),
logos en `frontend/public/brand/`, íconos PWA/favicon desde la cara crema sobre azul, logo
monocromo en el encabezado del PDF (`backend/apps/quotes/assets/`). La calculadora pública
muestra tres precios por pieza (amigos 100%, público 200%, mayoreo 75%, márgenes editables).
Usuarios: botón Reactivar (`PUT /admin/users/{id}/reactivate/`), +52 automático
(`core/phone.py`), y se borraron 20 usuarios de prueba con sus pedidos.

### Catálogo de temporada + lector de .gcode.3mf ✅ (completo — 2026-11-16)

Para responder precios rápido cuando un cliente pregunta. App nueva `catalog`
(`Product`: gramos y horas por pieza, piezas por placa, material, impresora, minutos
de mano de obra, extras, temporada). `calculate_product_prices()` usa las tarifas de
`BusinessConfig` (luz, mano de obra, % de fallas) y la depreciación de la impresora;
tres precios con márgenes 200/100/75, redondeo hacia arriba al peso. Temporadas
(`Season`) con fechas fijas de México (Día del Padre = 3er domingo de junio) y aviso de
producción 42 días antes (`PRODUCTION_LEAD_DAYS`).

- Endpoints admin: `GET/POST /admin/catalog/products/` (`?season=`),
  `GET/PUT/DELETE /admin/catalog/products/{id}/`, `GET /admin/catalog/upcoming/`,
  `POST /admin/catalog/parse-3mf/` (lee `Metadata/slice_info.config` del .gcode.3mf,
  no guarda nada).
- Frontend: `AdminCatalogView.vue` (`/admin/catalog`, "Productos de temporada"),
  aviso de la próxima fecha en el dashboard.
- Calculadora pública: nuevo campo "Desperdicio y fallas (%)".
- Paquetes por producto (`Product.bundles`, JSON `[{pieces, discount_percentage}]`,
  máx. 6, mín. 2 piezas, descuento 0–90% sobre el precio de público). El precio del
  paquete se redondea hacia arriba al peso; `below_wholesale` avisa si la pieza queda
  abajo del precio de mayoreo. Botón "Copiar precios" arma el texto para WhatsApp.
- 965 tests de backend pasando, `npm run build` limpio, verificado en vivo con el
  .gcode.3mf real de esferas.

### Selector de tipo de cliente, cotización a pantalla completa y PDF nuevo ✅ (completo — 2026-11-18)

- `ClientTierPicker.vue` (Público 200% / Conocidos 100% / Mayoreo 75%) en "Cotización
  rápida" y en "Crear cotización" de un pedido; llena el campo de margen y avisa si es
  personalizado. Los 3 márgenes salen de Configuración (ver sección
  "Márgenes por tipo de cliente en Configuración", 2026-11-19).
- `AdminQuickQuoteView.vue`: dos columnas a todo el ancho; formulario a la izquierda y
  resultado fijo a la derecha (precio grande, ganancia, desglose, botones de PDF). El
  precio se recalcula en vivo (pausa de 400 ms, solo con peso y tiempo válidos; descarta
  respuestas viejas); ya no hay botón "Calcular". Lo mismo en "Crear cotización" de
  `AdminOrderDetailView.vue` (página más ancha, `max-w-6xl`, cuando hay formulario de
  cotización; "Crear cotización" se deshabilita mientras el precio se actualiza).
- `quotes/pdf_service.py` reescrito con la estructura de los ejemplos del dueño (factura
  y cotización): encabezado con título y folio → banda De / Para / Fechas → tabla de
  conceptos → totales a la derecha → opciones de pago → notas → banda gris al pie. Los 3
  generadores (pedido, cotización rápida, estimado público) comparten los mismos
  helpers. Mismo criterio de visibilidad: la copia cliente no ve costos, ganancia, IVA
  ni ajuste de redondeo. Todo texto libre pasa por `escape()`. Cada PDF cabe en una hoja.
- La etiqueta "5% de descuento" de las opciones de pago ahora sale del porcentaje real.
- 965 tests de backend pasando, `npm run build` limpio.

### Responsive, pantalla completa y accesibilidad WCAG AA ✅ (completo — 2026-11-18)

Auditoría automática con axe-core + medición de desbordes en 19 pantallas × 3 tamaños
(375/768/1440 px): antes 7 tipos de falla (contraste en ~todas las pantallas, selects sin
nombre, saltos de título, regiones sin `<main>`, interactivo anidado en las tarjetas de
precio de `/quote`, dos `<aside>` sin nombre); después **cero fallas y cero desbordes**.

- Todas las vistas a ancho completo (antes `max-w-2xl`…`max-w-6xl`). `/quote`: costos en
  2 columnas + "Precio final" fijo a la derecha; FAQ en 2 columnas; políticas en 2
  columnas de texto. Detalles del pedido en 4 columnas en pantallas anchas.
- Celular: usuarios, pedidos, descuentos, materiales, impresoras y mano de obra ya no
  enciman texto (filas con `flex-wrap`); formularios de cotización en una columna;
  "Consultar" de la tarifa CFE ya no se corta; columnas vacías de Producción más bajas.
- Contraste: `text-line/60|50` → `/70`, secciones del menú `fg/30` → `fg/55`, iniciales
  de usuario en crema, "Inactivo" de cupones legible, 404 visible. 49 títulos de tarjeta
  `h3` → `h2`. 11 `<select>` con `aria-label`. Foco visible global (`:focus-visible`).
- Paneles de resultado (cotización rápida, crear cotización del pedido, exprés pública):
  misma altura que su formulario; precio arriba, desglose y gráfica `CostDonut.vue`
  (compartida, segmentos en `utils/costSegments.ts`) centrada en medio, botones abajo;
  estado vacío centrado antes de calcular. En `/quote` las tarjetas van en parejas de altura
  parecida y la última ocupa las 2 columnas. 29 etiquetas ligadas a su campo (`for`/`id`).

### Niveles de acabado + PDF con paleta Tonko ✅ (completo — 2026-11-18)

- Cotizar (rápida y del pedido): sin campo de margen (solo `ClientTierPicker`, default
  Público 200%). El checkbox de post-procesado se reemplazó por `FinishLevelPicker.vue`
  (0 Crudo · 1 Básico · 2 Estándar · 3 Premium · 4 Pintado), default 0.
- Fórmula oficial (`quotes/services.py`, `docs/business/05-cost-calculator.md`):
  consumibles = peso × `post_processing_cost_per_gram` × 0/0/1/2/3; niveles 3–4 suman
  10% de merma a `risk_cost`. `finish_level` nuevo en `Quote` (migración 0007) y en los
  serializers de cotizar/calcular; sin él, `include_post_processing` = nivel 2/0 (los
  endpoints públicos siguen igual). Al elegir nivel, la UI precarga los minutos típicos
  en la categoría de mano de obra "Post-procesado".
- PDF (`pdf_service.py`) sobre blanco: ajolote a color + barra coral + contacto; título
  grande en cobalto; Para / Fechas / bloque cobalto con el total a pagar; tablas con
  encabezado cobalto; total final en bloque cobalto; pie con Términos | ¿Dudas? | Pago y
  "GRACIAS POR TU PREFERENCIA". Cortes coral en dos esquinas, franja de tinta a la
  izquierda y el ajolote al 7% de opacidad abajo a la derecha (`assets/logo-watermark.png`,
  generado de `logo-color.png`). Ambas copias caben en una hoja.
- WhatsApp del negocio en Configuración → Contacto (`BusinessConfig.whatsapp_number`, 10
  dígitos; el serializer acepta espacios/guiones/+52; migración `configuration/0007`).
  Sale en el encabezado del PDF, en "¿Dudas?" con un QR a `wa.me/52…` y en la banda
  cobalto del pie; vacío = no se muestra.
- Recuadro "Datos para transferir" en la copia cliente de las cotizaciones (pedido y
  rápida), debajo de las opciones de pago: banco, titular, CLABE, cuenta, tarjeta y
  concepto (folio o nombre), desde Configuración → Instrucciones de pago. No sale en la
  copia admin ni en el estimado público. El desglose interno oculta renglones en $0.
- Avisos al cliente (`notifications/services.py`): "cotización lista" dice que le mandas
  el PDF por WhatsApp; "comprobante rechazado" pide otro comprobante por WhatsApp.
- Tarifa de post-procesado en la BD de desarrollo bajada a $0.10/g.

### WhatsApp, lector de .gcode.3mf, piezas y limpieza de código muerto ✅ (completo — 2026-11-19)

- **Enviar por WhatsApp** (detalle de pedido y cotización rápida): abre WhatsApp Web
  (`web.whatsapp.com/send`, siempre en la misma pestaña "tonko-whatsapp-web"; sin API) con el
  mensaje listo (`utils/whatsapp.ts`) y descarga la copia cliente del PDF para adjuntarla.
  El detalle admin del pedido ahora trae `customer_first_name`/`customer_phone`.
- **`QuotePiecesEditor.vue`** (ambas pantallas de cotizar): "Leer .gcode.3mf" usa
  `/admin/calculator/parse-3mf/`, suma todas las placas, llena peso y tiempo, y arma la lista
  de piezas (nombre sin extensión, cantidad, gramos c/u). Las piezas se guardan en
  `Quote.items` (JSON, migración `quotes/0008`) y el PDF las muestra como renglones; el
  total se reparte por gramos × cantidad (o por cantidad si falta algún peso), solo
  presentación (`QuotePDFService._piece_rows`). El precio sigue saliendo del peso y
  tiempo totales.
- Teléfono del cliente con formato en el PDF (`core/phone.format_mx_phone`).
- **Código muerto eliminado**: OTP completo (modelo `OTPCode` — migración
  `authentication/0003`, servicio, serializers, throttles, settings), chat con IA
  (`ChatService`, `ChatWidget.vue`, dependencia `anthropic`), portal de cliente en backend
  (crear/ver/cancelar/repetir pedido, eventos, cotizaciones y pagos del cliente, subir
  comprobante, direcciones y envíos del cliente), endpoints públicos sin uso
  (estimado manual, impresoras, materiales, instrucciones de pago, validar cupón) y sus
  serializers/selectores/pruebas. Se conservan los endpoints admin aunque algunos no
  tengan pantalla (reembolso, horario de atención, historial de pagos por cliente).
- 770 pruebas (antes 969; las 199 quitadas cubrían el código eliminado). Auditoría de
  19 pantallas × 3 tamaños: cero desbordes, cero fallas de axe.

### Fecha de entrega estimada con secado ✅ (completo — 2026-11-19)

- `production/services.py`: `delivery_business_days(priority, finish_level)` (Normal 5–7,
  Urgente 2–3, Express 1–2 días hábiles; +1 Premium, +2 Pintado) y `add_business_days()`
  (salta sábados, domingos y `Holiday`). Regla en `docs/architecture/01-business-rules.md`.
- `OrderStatusTransitionService.transition()` fija `order.estimated_delivery_date` una sola
  vez al pasar de APPROVED/PENDING_DEPOSIT a DEPOSIT_PAID/FULLY_PAID (extremo alto del rango).
- `QuoteCalculatorService.calculate()` devuelve `delivery_days_min/max`; se muestran bajo el
  precio en ambas pantallas de cotizar y como "Entrega estimada" en el PDF (no en el
  estimado público). El detalle del pedido muestra la fecha cuando ya existe.

### Márgenes por tipo de cliente en Configuración + detección de colores ✅ (completo — 2026-11-19)

- `BusinessConfig`: `profit_margin_percentage` es ahora el margen **Público** (y el default
  de cualquier cotización); nuevos `friends_margin_percentage` (100) y
  `wholesale_margin_percentage` (75) — migración `configuration/0008`. Configuración →
  "Ganancia, descuentos e impuestos" los edita. Única fuente: `configuration.services.tier_margins()`, `ClientTierPicker` (prop `margins`, cargada de la configuración en ambas
  pantallas de cotizar) y la calculadora pública (`GET /api/v1/quotes/client-tiers/`).
- El lector de `.gcode.3mf` reporta los colores con filamento usado por placa
  (`parse_sliced_3mf` → `colors`). `QuotePiecesEditor` los muestra; `FinishLevelPicker`
  (prop `colorCount`) avisa si se elige Premium/Pintado con un archivo multicolor. El
  nivel de acabado lo sigue eligiendo el admin; el secado solo se suma en niveles 3–4.

### Catálogo de temporada eliminado ✅ (completo — 2026-11-19)

A petición del usuario se quitó todo el catálogo de temporada: app `catalog` (modelo
`Product`, temporadas, paquetes, precios por producto, `/admin/catalog/…`; tablas borradas
con `migrate catalog zero`), `AdminCatalogView.vue`, su ruta, el enlace "Productos de
temporada" del menú (la sección del menú ahora se llama "Recursos") y el aviso de próxima
fecha del dashboard. Los 7 productos que había quedaron respaldados en
`C:\Users\PC\Documents\Tonko - Proyecto Claude\respaldo-catalogo-2026-11-19.json`
(formato `dumpdata`). Lo que sí se usaba fuera del catálogo se movió: el lector de
`.gcode.3mf` a `quotes/services.parse_sliced_3mf` + `POST /admin/calculator/parse-3mf/`
(pruebas en `quotes/tests/test_sliced_file.py`) y `tier_margins()` a
`configuration/services.py`. Las secciones históricas de abajo que mencionan el catálogo
describen cómo era antes de esta fecha.

### Copias por archivo en el lector de .gcode.3mf ✅ (completo — 2026-11-20)

`QuotePiecesEditor.vue`: cada `.gcode.3mf` leído queda en una lista con su campo
**Copias** (si piden imprimir el mismo archivo 2 veces, se pone 2) y se pueden leer varios
archivos distintos. Peso, tiempo y cantidades de piezas = suma de cada archivo × sus copias;
se recalcula al cambiar copias o quitar un archivo. Los nombres de pieza pierden la
extensión aunque Bambu le agregue sufijo (`base.stl_A` → `base_A`).

### Catálogo de temporada restaurado, sin productos ✅ (completo — 2026-11-21)

A petición del usuario volvió la sección "Catálogo → Productos de temporada" del menú
(`/admin/catalog`, ícono `IconArchiveBox`). La app `catalog` se reconstruyó del historial
de la sesión anterior (modelo, servicios, serializers, vistas, pruebas y
`AdminCatalogView.vue`), adaptada a lo actual: márgenes de `configuration.services.tier_margins()`
y lector de `.gcode.3mf` en `POST /admin/calculator/parse-3mf/`. Migración nueva
`catalog/0001_initial`. La vista sigue las reglas de pantalla completa y accesibilidad
(raíz `p-4 sm:p-6 w-full`, productos en 2 columnas en `xl`, títulos de modal `h2`). Los 7
productos del respaldo se cargaron y luego se borraron por petición del usuario: el
catálogo queda vacío (respaldo intacto en `Documents\Tonko - Proyecto Claude\`). El aviso
de próxima fecha del dashboard no se restauró.

### Existencia de piezas ya impresas ✅ (completo — 2026-12-22)

`Product.stock_quantity` (migración `catalog/0003`): piezas listas para vender, con botones −/+ en
cada producto del catálogo (`PUT /admin/catalog/products/{id}/` con `stock_quantity`). Sin pedido
mínimo para estas piezas (ver `docs/business/07-market-ceiling.md`).

### Techos de mercado en el sistema ✅ (completo — 2026-12-22)

`MarketCeiling` (app `catalog`, migración `0005`, siembra el techo de Fichas): CRUD en
`/admin/catalog/ceilings/` y pantalla `/admin/market-ceilings` (menú Catálogo). Origen A/B por fecha
(90 días, `ceiling_origin()`). `MarketCeilingCheck.vue` en ambas pantallas de cotizar: techo registrado,
por categoría (origen D, extremo bajo, +20 % temporada / +30 % personalizado) o escrito a mano; caso
1/2/3 con IVA y botón "Cobrar al techo" que pone el margen exacto. Regla: `docs/business/07-market-ceiling.md`.

### Venta de piezas en existencia ✅ (completo — 2026-12-22)

`StockSale` (app `catalog`, migración `0004`): botón "Vender" en cada producto (piezas, tipo de cliente,
precio por pieza). `sell_from_stock()` bloquea la fila, valida existencia y congela costo y horas;
`undo_stock_sale()` regresa las piezas. Endpoints: `POST /admin/catalog/products/{id}/sell/`,
`GET /admin/catalog/sales/` (últimas 20), `DELETE /admin/catalog/sales/{id}/`. Suman a ingresos y a la
ganancia real del dashboard (precio − costo, sin restar IVA).

### Plan de impresión por día ✅ (completo — 2026-12-22)

`QuotePiecesEditor.vue`: si las placas marcadas (× copias) pasan de un día de impresora, muestra
"Plan de impresión: N días" con qué placas van cada día (`planPlatesByDay()` en
`utils/pricingRules.ts`, días de 12 h = `PRINT_HOURS_PER_DAY` del backend; una placa no se parte).



### Seguimiento, cobranza, gastos y mínimos editables ✅ (completo — 2026-12-23)

- Dashboard: "Entregas en riesgo" (`late_orders`: fecha estimada vencida o a ≤2 días y sin terminar;
  `FULLY_PAID` solo cuenta si nunca pasó por READY), "Saldos por cobrar" (`balances_due`: READY/
  PENDING_BALANCE/DELIVERED con total aceptado > pagos confirmados, botón de recordatorio por WhatsApp) y
  "Cotizaciones sin respuesta" (`unanswered_quotes`: PENDING con 2+ días, botón de seguimiento).
- Rentabilidad por impresora usa la ganancia real (pedidos entregados: cobrado − IVA − costo) y muestra
  ganancia por hora. Las ventas de existencia no entran (no guardan impresora).
- `BusinessConfig.min_profit_per_hour` (30) y `min_order_amount` (100), migración `configuration/0010`;
  el frontend los lee en `pricingRules.minimums` (carga en `AppLayout`, se actualiza al guardar Configuración).
- Usuarios → "Historial" por cliente (`GET /admin/users/{id}/payments/`); el ticket promedio ahora es por
  pedido (antes por pago) y se agregó `last_payment_at`.
- Gastos (`Expense` en `catalog`, migración `0006`; `/admin/expenses`, menú junto a Rentabilidad):
  `GET/POST /admin/catalog/expenses/`, `DELETE /admin/catalog/expenses/{id}/`. Resumen de 6 meses:
  filamento comprado contra `material_cost` de cotizaciones de pedidos entregados.

### Tipos de cliente editables ✅ (completo — 2026-12-04)

Los 3 márgenes fijos (Público/Conocidos/Mayoreo en `BusinessConfig`) pasan a un catálogo
`ClientTier` (nombre, margen, orden, activo) — migración `configuration/0009` siembra
Público 200 · Amigos 100 · Familiares 100 · Mayoreo 75 con los márgenes que ya había y
quita `friends_/wholesale_margin_percentage`. `profit_margin_percentage` queda como margen
por defecto si no hay tipos activos. Se editan en Configuración → "Tipos de cliente"
(`/admin/client-tiers/`, se guardan solos, ↑/↓ para ordenar; el primero es el que se elige
por defecto). `tier_margins()` regresa la lista; `ClientTierPicker` (prop `tiers`), catálogo
(`pricing.tiers`, paquetes sobre el primer tipo, `below_lowest_price`) y calculadora pública
(`GET /quotes/client-tiers/` → lista) usan esa misma fuente.

### Proyecto de impresión automatizada (separado) — 2026-12-06

`C:\Users\PC\print-automation\` (su propio `CLAUDE.md`): diseño, laminado con Bambu Studio
y envío a la A1 vía MCP `bambu-lab`. No es parte de este repo ni toca su código; se conecta
solo por la API: su `.gcode.3mf` se sube en "Leer .gcode.3mf" para cotizar, no imprime un
pedido que no esté en `DEPOSIT_PAID`/`FULLY_PAID` (luego lo pasa a `PRINTING` por
`PUT /admin/orders/{id}/status/`) y compara el AMS con `GET /admin/materials/`. Archivos de
un pedido con la regla de nombres de Tonko.

### Siguiente paso inmediato
Despliegue — ver `docs/deployment/09-deployment.md` y
`docs/deployment/10-vps-setup-guide.md`. También sigue pendiente comitear el
trabajo acumulado (ver nota de la conversación: varios días de cambios sin
commit).

---

## Patrones establecidos

### Respuestas de API
Siempre usar helpers de core/responses.py:
- success_response(data, message)
- created_response(data, message)
- error_response(message, errors, status_code)

### Permisos
Siempre usar permisos de core/permissions.py:
- IsAdmin
- IsCustomer
- IsOwnerOrAdmin

### Modelos
- Entidades principales heredan de core.models.BaseModel
- Entidades con soft delete heredan de core.models.SoftDeleteModel

### Servicios
La lógica de negocio nunca va en views.py.
Siempre va en services.py de cada app.

### Transiciones de estado
Nunca modificar order.status directamente.
Siempre usar OrderStatusTransitionService.
Fuente oficial: docs/appendices/status-flow.md

---

## Comandos útiles

```powershell
# Desde C:\Users\PC\tonko\backend\

# Correr servidor
.\venv\Scripts\python manage.py runserver

# Ejecutar pruebas
.\venv\Scripts\python -m pytest

# Ejecutar pruebas de una app específica
.\venv\Scripts\python -m pytest apps/orders/

# Migraciones
.\venv\Scripts\python manage.py makemigrations
.\venv\Scripts\python manage.py migrate

# Datos iniciales
.\venv\Scripts\python manage.py seed_initial_data

# Verificar
.\venv\Scripts\python manage.py check
```

---

## Notas importantes

- AUTH_USER_MODEL = "authentication.User" — no cambiar
- USERNAME_FIELD = "phone" — autenticación por teléfono, no username
- En desarrollo el OTP se imprime en consola, no se envía por WhatsApp
- Email: en dev usa `console.EmailBackend` (imprime en consola), en prod configurar `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` + credenciales SMTP
- WhatsApp: servicio preparado pero no-op — requiere Meta Business API (el usuario configura después)
- PWA: agregar iconos en `frontend/public/icons/icon-192.png` y `icon-512.png` para instalación completa
- Sin i18n a propósito: la app es exclusivamente español México, decisión explícita del usuario (2026-09-16) — no reintroducir vue-i18n ni un selector de idioma
- SQLite solo para desarrollo, PostgreSQL para producción
- psycopg2-binary no tiene wheel para Python 3.14 todavía